"""Generate twenty Vietnamese defence Q&A pairs for the final single-model explorer."""

from pathlib import Path
import json
import html
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
B = len(json.loads((ROOT / "docs/browser_checks.json").read_text())["checks"])
Q = [
    (
        "Mục đích của HouseLens là gì?",
        (
            "Cung cấp thông tin giá giao dịch lịch sử theo số phòng, khu vực, diện tích"
            " và chất lượng hoàn thiện; giúp người xem tìm các nhà cùng khoảng giá để so"
            " sánh thuộc tính, tiện ích. Một ước tính Ridge là chức năng tùy chọn. Mục"
            " đích chính là khám phá dữ liệu và so sánh rõ ràng, không phải cam kết định"
            " giá mua bán."
        ),
    ),
    (
        "Dữ liệu lấy ở đâu và có bao nhiêu dòng?",
        (
            "Bảng ames_raw trong gói CRAN AmesHousing 0.0.4, gồm 2.930 giao dịch và 82"
            " cột gốc, tại Ames, Iowa, Mỹ, giai đoạn 2006–2010. Gói nguồn công bố GPL-2;"
            " project giữ archive, từ điển, giấy phép và SHA-256. Đây là bản đầy đủ,"
            " không phải train 1.460 dòng của Kaggle. Không có dữ liệu giá nhà Việt Nam"
            " hiện tại."
        ),
    ),
    (
        "Số phòng, vị trí, độ hoàn thiện được định nghĩa thế nào?",
        (
            "BedroomAbvGr là số phòng ngủ trên mặt đất; TotRmsAbvGrd là phòng trên mặt"
            " đất không tính phòng tắm; FullBath là phòng tắm đầy đủ trên mặt đất."
            " Neighborhood là mã khu vực Ames. OverallQual là chất lượng vật liệu và hoàn"
            " thiện 1–10, không phải phần trăm công trình xây xong. Tuổi nhà hiển thị là"
            " tuổi tại lần bán được ghi nhận."
        ),
    ),
    (
        "Biểu đồ năm 2006–2010 tính gì?",
        (
            "Nhóm theo YearSold, cộng giá SalePrice và chia số giao dịch trong mỗi năm."
            " Đây là trung bình số học của giá bán thật, gồm các giao dịch khớp bộ lọc."
            " Mỗi điểm có n; năm không có giao dịch hiện N/A và ngắt đường, không điền 0."
            " Không dùng YearBuilt để nhóm năm bán."
        ),
    ),
    (
        "Giá trung bình các năm có phải tỷ lệ tăng giá nhà không?",
        (
            "Không thể kết luận như vậy vì mỗi năm bán các căn khác nhau, với số lượng và"
            " chất lượng khác nhau. Ví dụ 2007 có trung bình khoảng 185.138 USD trên 694"
            " giao dịch; 2010 khoảng 172.598 USD trên 341 giao dịch. Đây là khác biệt"
            " giữa nhóm giao dịch, không phải giá của cùng một căn thay đổi theo thời"
            " gian."
        ),
    ),
    (
        "Bấm vào một căn nhà thì xuất hiện gì?",
        (
            "Hồ sơ gồm giá thật, phòng, khu vực, diện tích, chất lượng, tuổi lúc bán, năm"
            " xây/sửa, garage, loại nhà và mã PID. Có bảng đầy đủ 82 trường gốc, một lần"
            " bán ghi nhận và danh sách tối đa 6 căn cùng khoảng giá. Có thể mở căn khác"
            " trực tiếp từ bảng hoặc đầu cột tiện ích."
        ),
    ),
    (
        "Có đầy đủ lịch sử mua bán và ảnh nhà không?",
        (
            "Không. Mỗi PID chỉ xuất hiện một lần, nên nguồn chỉ có một giao dịch:"
            " tháng/năm, giá, loại và điều kiện bán. Không có lịch sử trước/sau đầy đủ,"
            " chủ sở hữu, địa chỉ chính xác hay ảnh từng nhà. Project ghi rõ giới hạn,"
            " không tự tạo lịch sử hoặc gắn ảnh của nhà khác."
        ),
    ),
    (
        "Thuật toán tìm nhà cùng mức giá là gì?",
        (
            "Lọc các căn khác ID có chênh giá tuyệt đối không vượt tỷ lệ cho phép nhân"
            " giá căn đang chọn. Các cửa sổ là đúng cùng giá, ±5%, ±10% mặc định và ±20%."
            " Sắp theo chênh giá, sau đó chênh diện tích sống, rồi ID để ổn định; lấy tối"
            " đa 6. Đây là thuật toán lọc/sắp xếp minh bạch, không phải một mô hình"
            " machine learning khác."
        ),
    ),
    (
        "Tại sao các căn cùng giá vẫn có số phòng hoặc tiện ích khác nhau?",
        (
            "Giá còn liên quan diện tích, vị trí, tuổi, chất lượng, loại nhà, thời điểm"
            " và điều kiện giao dịch. Các đặc điểm có thể bù trừ nhau hoặc có yếu tố chưa"
            " được quan sát. Chức năng so sánh giúp thấy trade-off của các giao dịch"
            " thật; không kết luận một tiện ích riêng gây ra chênh lệch giá."
        ),
    ),
    (
        "Bảng tiện ích lấy dữ liệu và mã hóa như thế nào?",
        (
            "Dùng trường gốc cho điều hòa trung tâm, garage, tầng hầm, lò sưởi, sàn ngoài"
            " trời, sân hiên/phòng nắng và hồ bơi. Số dương là có; số 0 hoặc Central"
            " Air=N là không; thiếu thông tin là Unknown. Ô hiển thị cả số liệu như chỗ"
            " đậu xe hoặc sqft, có tooltip và bảng thay thế. Không dùng số đã điền thiếu"
            " cho model để giả thành tiện ích quan sát thật."
        ),
    ),
    (
        "Có so sánh gần trường học hay giao thông công cộng không?",
        (
            "Chưa có các trường đó trong dữ liệu hiện tại. Tiện ích đang nói là tiện ích"
            " của căn nhà. Neighborhood không cung cấp khoảng cách tới trường, trạm xe"
            " hay cửa hàng. Muốn bổ sung phải có nguồn thật, phép ghép theo địa điểm và"
            " quyền sử dụng phù hợp."
        ),
    ),
    (
        "Vì sao bỏ các phần Model Comparison, Held-out Accuracy, Where Estimates Miss?",
        (
            "Đó là các phần trình bày đánh giá kỹ thuật. Người dùng muốn tập trung xem"
            " giá và so sánh nhà nên HTML, listener và hàm vẽ các phần đó đã được xóa"
            " khỏi giao diện. Đánh giá số liệu của Ridge vẫn có trong report để chứng"
            " minh chất lượng phần data science. Không chỉ dùng CSS để giấu các biểu"
            " đồ cũ."
        ),
    ),
    (
        "Dự đoán còn dùng bao nhiêu model?",
        (
            "Chỉ một Ridge regression; code fit các model khác đã được bỏ. Ridge học log"
            " giá, với phạt L2 để co các hệ số khi biến diện tích và số phòng có tương"
            " quan. Alpha thử trên grid 0.01, 0.1, 1, 10, 100 bằng CV train và chọn 10."
            " Không có model selector hoặc bảng so sánh nhiều model."
        ),
    ),
    (
        "Form ước tính một căn khác chạy thế nào?",
        (
            "Mở Optional estimated price trong hồ sơ. Có đủ 18 đầu vào, khởi tạo từ căn"
            " đang chọn và cho sửa thành một cấu hình khác. JavaScript chuẩn hóa và"
            " one-hot bằng tham số train đã xuất, tính intercept cộng tổng x*beta rồi exp"
            " để về USD. Chỉ dùng Ridge đã fit, không huấn luyện lại và không cần API."
            " Các nhà tương đồng vẫn tìm theo giá giao dịch thật của căn đang chọn."
        ),
    ),
    (
        "Ước tính này có dự báo giá tương lai không?",
        (
            "Không. Model học giao dịch Ames 2006–2010; năm bán không phải predictor và"
            " không có cơ chế dự báo thị trường theo thời gian. Form là ước tính cấu hình"
            " đặc điểm theo mẫu lịch sử. Muốn định giá hiện tại hoặc dự báo tương lai"
            " phải có dữ liệu mới, thiết kế theo thời gian và đánh giá độc lập."
        ),
    ),
    (
        "Làm sạch, chia dữ liệu và tránh leakage ra sao?",
        (
            "Kiểm tra trùng, giá/diện tích không hợp lệ và năm bán; thực tế giữ đủ 2.930"
            " dòng. Chia seed 42 thành 2.344 train và 586 test. Trung vị điền thiếu,"
            " scaler và encoder chỉ fit trên train và fit lại trong mỗi fold CV. Test"
            " không chọn alpha hoặc bootstrap. Các trường gốc dùng so sánh tiện ích tách"
            " khỏi dữ liệu đã điền dùng cho mô hình."
        ),
    ),
    (
        "Kết quả Ridge bao nhiêu và có phải accuracy 91% không?",
        (
            "Trên 586 nhà test, log RMSE khoảng 0,1275; MAE 17.102 USD; RMSE USD 33.351;"
            " MdAPE 6,60%; log R-squared 0,9121. Đây là hồi quy nên không gọi là accuracy"
            " 91,21%. MAE là sai lệch tuyệt đối trung bình, không phải sai số tối đa cho"
            " mỗi căn; MdAPE là trung vị sai số phần trăm tuyệt đối."
        ),
    ),
    (
        "Hệ số và khoảng 95% có ý nghĩa gì?",
        (
            "Hệ số thể hiện liên hệ điều kiện khi giữ các biến còn lại cố định. Ridge"
            " bootstrap 1.000 lần lấy lại các dòng train, giữ preprocessing và alpha cố"
            " định, lấy percentile 2,5 và 97,5. Khoảng này chưa tính bất định từ lựa"
            " chọn/preprocessing và không phải khoảng dự đoán của từng nhà. Không dùng hệ"
            " số làm lợi nhuận bảo đảm khi sửa nhà."
        ),
    ),
    (
        "D3 và các file code đóng vai trò gì?",
        (
            "core.js chứa summary, filterRecords, yearlyPriceSummary, comparableHouses,"
            " amenityComparison và predictLog, không phụ thuộc DOM. charts.js dùng"
            " scaleLinear cho số, scaleBand cho hàng/cột tiện ích, keyed"
            " enter/update/exit cho điểm và brushX cho diện tích. app.js giữ state và"
            " điều phối sự kiện; profile.js hiện hồ sơ và so sánh; estimator.js xử lý"
            " form Ridge; dom.js, data.js và labels.js hỗ trợ giao diện. Python chuẩn"
            " bị dữ liệu, CV và xuất JSON. About this project giới thiệu dữ liệu, vai"
            " trò và giải thích từng nhóm feature trên index.html."
        ),
    ),
    (
        "Đã kiểm thử gì và còn giới hạn gì?",
        (
            "Đã chạy 17 test JavaScript và 10 test Python; đối chiếu toàn bộ 2.930 dự"
            f" đoán Ridge Python–JS (lệch log tối đa khoảng 1,78e-15); {B} kiểm tra thật"
            " bằng Chromium cho bộ lọc, hồ sơ, tiện ích, giá năm và form. Chưa chứng"
            " minh độ chính xác ngoài Ames, usability hoặc chứng nhận accessibility;"
            " Firefox/Edge và review của nhóm vẫn cần thực hiện. Phải bổ sung tên tác"
            " giả và tự hiểu code trước khi nộp."
        ),
    ),
]
md = (
    "# HouseLens 3 — 20 câu hỏi bảo vệ và cách trả lời\n\nBản cập nhật theo giao diện xem"
    " giá và so sánh tiện ích, chỉ dùng một Ridge. Dữ liệu lịch sử Ames 2006–2010; không"
    " phải giá Việt Nam hiện tại.\n"
)
for i, (q, a) in enumerate(Q, 1):
    md += f"\n## {i}. {q}\n\n{a}\n"
md += """
## Demo ngắn

1. Mở đúng OPEN_HouseLens_v3.html; xác nhận nhãn HOUSELENS 3 / HOME EXPLORER.
2. Lọc số phòng, khu vực và chất lượng; đọc n và giá quan sát.
3. Xem đường giá trung bình 2006–2010 rồi giải thích khác biệt thành phần giao dịch.
4. Bấm một điểm để mở hồ sơ, tuổi lúc bán và lần bán ghi nhận.
5. Chọn cùng giá hoặc ±10%, so sánh phòng, vị trí, diện tích và bảng tiện ích; bấm Open một căn khác.
6. Đọc Unknown đúng nghĩa, không coi dữ liệu thiếu là không có tiện ích.
7. Nếu cần, mở Optional estimated price, sửa cấu hình 18 biến và chạy một Ridge. Kết thúc bằng giới hạn dữ liệu lịch sử.
"""
(ROOT / "docs/DEFENSE_QA_VI.md").write_text(md)
font = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("DV", str(font / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-Bold", str(font / "DejaVuSans-Bold.ttf")))
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="BVI",
        fontName="DV",
        fontSize=10,
        leading=16,
        spaceAfter=9,
        textColor=colors.HexColor("#243a4e"),
    )
)
styles.add(
    ParagraphStyle(
        name="QVI",
        fontName="DV-Bold",
        fontSize=11.2,
        leading=17,
        spaceBefore=12,
        spaceAfter=7,
        keepWithNext=True,
        textColor=colors.HexColor("#176f71"),
    )
)
styles.add(
    ParagraphStyle(
        name="TVI",
        fontName="DV-Bold",
        fontSize=22,
        leading=29,
        spaceAfter=15,
        textColor=colors.HexColor("#162f47"),
    )
)
story = []
for block in md.split("\n\n"):
    block = block.strip()
    if not block:
        continue
    if block.startswith("# "):
        story.append(Paragraph(html.escape(block[2:]), styles["TVI"]))
    elif block.startswith("## "):
        story.append(Paragraph(html.escape(block[3:]), styles["QVI"]))
    else:
        for line in block.split("\n"):
            story.append(Paragraph(html.escape(line), styles["BVI"]))


def footer(c, d):
    c.setFont("DV", 8)
    c.setFillColor(colors.HexColor("#526574"))
    c.drawString(42, 23, "HOUSELENS 3 | Tài liệu luyện bảo vệ | Ames 2006–2010")
    c.drawRightString(553, 23, str(d.page))


SimpleDocTemplate(
    str(ROOT / "output/HouseLens_Defense_QA_VI_v3.pdf"),
    pagesize=(595.28, 841.89),
    leftMargin=42,
    rightMargin=42,
    topMargin=38,
    bottomMargin=48,
    title="HouseLens 3 - 20 câu hỏi bảo vệ",
).build(story, onFirstPage=footer, onLaterPages=footer)
print("Generated 20 defence Q&A pairs for HouseLens 3")
