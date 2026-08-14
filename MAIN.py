import os
import cv2
import re
import ezdxf
import pytesseract
from PIL import Image
from openpyxl import Workbook

# ===================== 配置区域（只需要改这里路径）====================
CONFIG = {
    "img_path": "data/beam_draw.png",
    "dxf_path": "data/structure.dxf",
    "rebar_img_path": "data/rebar_mark_cut.png",
    "output_dir": "output",
    "excel_save_path": "output/recognition_result.xlsx"
}
# ====================================================================

# 1. 图纸图片预处理
def preprocess_drawing(img_path, save_dir):
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    img = cv2.imread(img_path)
    if img is None:
        print("【错误】图纸图片读取失败，请检查路径")
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 130, 255, cv2.THRESH_BINARY_INV)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    clean_img = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    save_path = os.path.join(save_dir, "processed_draw.png")
    cv2.imwrite(save_path, clean_img)
    print(f"✅ 图纸预处理完成，保存路径: {save_path}")
    return clean_img

# 2. 读取DXF矢量CAD图纸
def read_cad_dxf(dxf_path):
    try:
        doc = ezdxf.readfile(dxf_path)
    except Exception as e:
        print(f"【错误】DXF读取失败: {e}")
        return [], 0
    msp = doc.modelspace()
    line_count = 0
    text_list = []
    for entity in msp:
        if entity.dxftype() == "LINE":
            line_count += 1
        elif entity.dxftype() == "TEXT":
            text_list.append(entity.dxf.text)
    print(f"✅ DXF读取完成，线段总数: {line_count}")
    return text_list, line_count

# 3. OCR识别钢筋标注
def ocr_rebar_mark(img_path):
    try:
        img = Image.open(img_path)
    except Exception as e:
        print(f"【错误】钢筋标注图片读取失败: {e}")
        return []
    raw_text = pytesseract.image_to_string(img, lang="chi_sim+eng")
    pattern = r"Φ\d+@\d+"
    rebar_result = re.findall(pattern, raw_text)
    print(f"✅ OCR识别完成，提取钢筋标注: {rebar_result}")
    return raw_text, rebar_result

# 4. 识别结果导出Excel（可导入Revit批量建模）
def export_to_excel(dxf_text, rebar_list, save_path):
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "钢筋标注数据"
    ws1.append(["序号", "钢筋规格"])
    for idx, item in enumerate(rebar_list, start=1):
        ws1.append([idx, item])

    ws2 = wb.create_sheet(title="CAD图纸文本")
    ws2.append(["序号", "CAD文字内容"])
    for idx, text in enumerate(dxf_text[:20], start=1):
        ws2.append([idx, text])

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    wb.save(save_path)
    print(f"✅ 结果已导出Excel: {save_path}")

# 主入口
if __name__ == "__main__":
    print("========== BIM图纸AI识图 一键启动 ==========")
    # 步骤1 预处理图纸图片
    preprocess_drawing(CONFIG["img_path"], CONFIG["output_dir"])
    # 步骤2 读取DXF图纸
    cad_text, line_num = read_cad_dxf(CONFIG["dxf_path"])
    # 步骤3 识别钢筋标注
    raw_ocr_text, rebar_data = ocr_rebar_mark(CONFIG["rebar_img_path"])
    # 步骤4 导出Excel结果
    export_to_excel(cad_text, rebar_data, CONFIG["excel_save_path"])
    print("========== 全部流程执行完毕 ==========")
