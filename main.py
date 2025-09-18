import os
from time import sleep

import pyautogui, pytesseract, cv2,sys,time,win32gui,win32con,threading
from PIL import Image
import numpy as np
import tkinter as tk
import keyboard

# 设置Tesseract路径（需根据实际安装位置修改）
pytesseract.pytesseract.tesseract_cmd = r'.\tesseract_ocr\tesseract.exe'
# 关闭此选项，则是获取参考点。请保证简幻欢打开
auto_run = True
# 观看广告按钮的参考点，注意更换不同分辨率的显示器需要自己去重新设定参考点
REF_AD_X = 1637
REF_AD_Y=874
# 关闭按钮的参考点
END_AD_X = 2090
END_AD_Y = 165


def set_window_topmost(title="简幻欢", top = True):
    # 获取窗口句柄
    hwnd = win32gui.FindWindow(None, title)
    if not hwnd:
        print("窗口未找到")
        return False

    # 解除系统前台锁（关键步骤）
    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)  # 确保窗口非最小化
    if top:
        win32gui.SetWindowPos(
            hwnd,
            win32con.HWND_TOPMOST,  # 强制置顶
            0, 0, 0, 0,
            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW
        )
        # 激活到前台（突破权限限制）
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.1)  # 等待窗口刷新
    else:
        # 取消置顶（关键操作）
        win32gui.SetWindowPos(
            hwnd,
            win32con.HWND_NOTOPMOST,  # 取消置顶标志
            0, 0, 0, 0,
            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE
        )
    return True

def create_white_screen():
    # 创建独立窗口线程
    def white_screen_thread():
        root = tk.Tk()
        root.attributes("-fullscreen", True)
        root.configure(bg="white")
        root.attributes("-topmost", True)
        root.attributes("-disabled", True)
        root.bind("<Escape>", lambda e: root.destroy())
        root.mainloop()

    # 启动新线程
    thread = threading.Thread(target=white_screen_thread, daemon=True)
    thread.start()
    return thread  # 返回线程对象便于后续控制

def countdown(seconds):
    while seconds:
        # 计算剩余分钟和秒数
        mins, secs = divmod(seconds, 60)
        # 格式化为 MM:SS
        time_str = f"{mins:02d}:{secs:02d}"
        # 在同一行覆盖更新显示
        sys.stdout.write(f"\r倒计时剩余: {time_str}")
        sys.stdout.flush()
        # 暂停1秒
        time.sleep(1)
        seconds -= 1
    # 倒计时结束提示
    sys.stdout.write("\r时间到！\n")
    sys.stdout.flush()

def find_ad_coordinates(find_str):
    # 截取整个屏幕
    screenshot = pyautogui.screenshot()
    screenshot.save("screenshot_pillow.png")
    img_np = np.array(screenshot)
    img = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

    gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cv2.imwrite("1_gray.png", gray_img)

    blurred_img = cv2.GaussianBlur(gray_img, (3, 3), 0)
    cv2.imwrite("2_blurred.png", blurred_img)

    binary_img = cv2.adaptiveThreshold(
        blurred_img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 11, 2
    )
    cv2.imwrite("3_binary.png", binary_img)

    # 形态学闭运算
    kernel = np.ones((2, 2), np.uint8)
    closed_img = cv2.morphologyEx(binary_img, cv2.MORPH_CLOSE, kernel)
    cv2.imwrite("4_closed.png", closed_img)

    # 使用OCR识别中文文本及位置
    data = pytesseract.image_to_data(img, lang='chi_sim', config='--psm 11', output_type=pytesseract.Output.DICT)

    positions = []
    for i, text in enumerate(data['text']):
        if find_str in text and data['conf'][i] > 0:  # 置信度过滤
            x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
            positions.append((x, y, w, h))

    for (x, y, w, h) in positions:
        cv2.rectangle(
            img,
            (x, y),  # 左上角坐标
            (x + w, y + h),  # 右下角坐标
            (0, 255, 0),  # 绿色框（BGR格式）
            thickness=2  # 线宽
        )
    img_marks_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    Image.fromarray(img_marks_rgb).save("marked_screenshot.png")

    return positions

def click(coordinates):
    """查找Y坐标最大的元组并模拟鼠标点击"""
    # 验证坐标列表长度必须为3，因为有三个“观看”
    if len(coordinates) != 3:
        raise ValueError(f"坐标列表必须包含3个元素，当前数量: {len(coordinates)}")

    # 2. 查找Y坐标最大的元组（索引1位置）
    max_y_tuple = max(coordinates, key=lambda t: t[1])

    # 3. 提取点击坐标 (x, y)
    click_x, click_y = max_y_tuple[0], max_y_tuple[1]
    print(f"选中坐标: X={click_x}, Y={click_y} (Y值最大)")

    # 4. 执行鼠标点击
    pyautogui.click(click_x, click_y)
    print("鼠标点击执行完成")

if auto_run:
    while True:
        screen_thread = create_white_screen()  # 创建白屏减少干扰
        countdown(1)
        set_window_topmost()  # 将名字为“简幻欢”的窗口置顶

        # 获取坐标并打印
        coordinates = find_ad_coordinates("观看")
        if coordinates:
            print(f"文本坐标：{coordinates}")
        else:
            print("未找到目标文本")

        if len(coordinates) != 3:
            raise ValueError(f"坐标列表必须包含3个元素，当前数量: {len(coordinates)}")
        # 查找Y坐标最大的元组（索引1位置）
        max_y_tuple = max(coordinates, key=lambda t: t[1])
        # 提取点击坐标 (x, y)
        click_x, click_y = max_y_tuple[0], max_y_tuple[1]
        print(f"选中坐标: X={click_x}, Y={click_y} (Y值最大)")

        dx = click_x-REF_AD_X
        dy = click_y-REF_AD_Y
        end_x = END_AD_X + dx
        end_y = END_AD_Y + dy
        pyautogui.click(click_x, click_y) #鼠标点击
        t_cnt = 0
        while t_cnt < 31:
            if keyboard.is_pressed('esc'):
                print("检测到按下Esc，程序结束")
                os._exit(0)
            t_cnt += 0.2
            time.sleep(0.2)

        # 广告播放结束的关闭按钮参考点设置
        screenshot = pyautogui.screenshot()
        img_np = np.array(screenshot)
        img = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
        cv2.rectangle(
            img,
            (end_x, end_y),  # 左上角坐标
            (end_x + 50, end_y + 50),  # 右下角坐标
            (0, 255, 0),  # 绿色框（BGR格式）
            thickness=2  # 线宽
        )
        img_endmark_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        Image.fromarray(img_endmark_rgb).save("end.png")
        print(f"选中坐标: X={end_x}, Y={end_y}")
        pyautogui.click(end_x, end_y)
        countdown(5)
else:
    screen_thread = create_white_screen()  # 创建白屏减少干扰
    countdown(1)
    set_window_topmost()  # 将名字为“简幻欢”的窗口置顶

    # 获取坐标并打印
    coordinates = find_ad_coordinates("观看")
    if coordinates:
        print(f"文本坐标：{coordinates}")
    else:
        print("未找到目标文本")

set_window_topmost(top=False) # 取消置顶