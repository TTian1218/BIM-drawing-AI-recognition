import os
import cv2
import re
import ezdxf
import pytesseract
from PIL import Image
from openpyxl import Workbook

# ===================== 配置区域 ====================
CONFIG = {
    "base_img_prefix": "data/bim_draw_",
    "base_dxf_prefix": "data/structure_",
    "rebar_img_path": "data/rebar_mark_cut.png",
    "output_dir": "output",
    "excel_save_path": "output/批量图纸识别结果.xlsx",
    "total_draw_num": 13  # 一共13张图纸
}
# ==================================================

# 1. 图纸图片预处理
def preprocess_drawing(img_path, save_dir, draw_index):
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    img = cv2.imread(img_path)
    if img is None:
        print(f"【错误】第{draw_index}张图纸读取失败，请检查路径：{img_path}")
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 130, 255, cv2.THRESH_BINARY_INV)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    clean_img = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    save_path = os.path.join(save_dir, f"processed_draw_{draw_index}.png")
    cv2.imwrite(save_path, clean_img)
    print(f"✅ 第{draw_index}张图纸预处理完成")
    return clean_img

# 2. 读取DXF矢量CAD图纸
def read_cad_dxf(dxf_path, draw_index):
    try:
        doc = ezdxf.readfile(dxf_path)
    except Exception as e:
        print(f"【错误】第{draw_index}张DXF读取失败: {e}")
        return [], 0
    msp = doc.modelspace()
    line_count = 0
    text_list = []
    for entity in msp:
        if entity.dxftype() == "LINE":
            line_count += 1
        elif entity.dxftype() == "TEXT":
            text_list.append(entity.dxf.text)
    print(f"✅ 第{draw_index}张DXF读取完成，线段总数: {line_count}")
    return text_list, line_count

# 3. OCR识别钢筋标注（共用一张钢筋图例图，不需要每张都换）
def ocr_rebar_mark(img_path):
    try:
        img = Image.open(img_path)
    except Exception as e:
        print(f"【错误】钢筋标注图片读取失败: {e}")
        return []
    raw_text = pytesseract.image_to_string(img, lang="chi_sim+eng")
    pattern = r"Φ\d+@\d+"
    rebar_result = re.findall(pattern, raw_text)
    print(f"✅ OCR钢筋标注提取完成: {rebar_result}")
    return raw_text, rebar_result

# 4. 单张结果追加进Excel独立工作表
def export_to_excel(wb, dxf_text, rebar_list, sheet_name):
    ws1 = wb.create_sheet(title=f"{sheet_name}_钢筋数据")
    ws1.append(["序号", "钢筋规格"])
    for idx, item in enumerate(rebar_list, start=1):
        ws1.append([idx, item])

    ws2 = wb.create_sheet(title=f"{sheet_name}_CAD文本")
    ws2.append(["序号", "CAD文字内容"])
    for idx, text in enumerate(dxf_text[:20], start=1):
        ws2.append([idx, text])

# 主入口批量循环
if __name__ == "__main__":
    print("========== BIM批量图纸AI识图启动 ==========")
    # 新建一个总Excel文件，所有图纸存在一个文件不同工作表
    wb = Workbook()
    # 删除默认空白工作表
    wb.remove(wb.active)

    # 提前执行一次OCR（钢筋图例固定，不用每张重复识别）
    raw_ocr_text, rebar_data = ocr_rebar_mark(CONFIG["rebar_img_path"])

    total = CONFIG["total_draw_num"]
    for idx in range(1, total + 1):
        print(f"\n------ 开始处理第 {idx} / {total} 张图纸 ------")
        img_path = f"{CONFIG['base_img_prefix']}{idx}.png"
        dxf_path = f"{CONFIG['base_dxf_prefix']}{idx}.dxf"

        # 预处理图片
        preprocess_drawing(img_path, CONFIG["output_dir"], idx)
        # 读取CAD
        cad_text, _ = read_cad_dxf(dxf_path, idx)
        # 写入独立工作表
        export_to_excel(wb, cad_text, rebar_data, f"图纸{idx}")

    # 循环全部结束后统一保存一次Excel
    os.makedirs(os.path.dirname(CONFIG["excel_save_path"]), exist_ok=True)
    wb.save(CONFIG["excel_save_path"])
    print(f"\n✅ 全部{total}张图纸处理完毕，总结果文件：{CONFIG['excel_save_path']}")
    print("========== 批量执行结束 ==========")
