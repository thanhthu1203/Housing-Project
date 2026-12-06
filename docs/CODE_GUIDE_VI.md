# HouseLens 3 — giải thích code và thuật toán

## Luồng chính

CSV Ames → prepare.py kiểm tra/làm sạch/chia train-test → model.py fit **một Ridge** → enrich_properties.py ghép dữ kiện nguồn → JSON → core.js lọc/tính → charts.js vẽ D3 → app.js xử lý tương tác.

Giao diện tập trung giá quan sát, giá theo năm và so sánh nhà cùng khoảng giá. Không còn HTML, listener hay hàm render cho Model Comparison, Held-out Accuracy, Where Estimates Miss hoặc đồ thị hệ số. Không thêm ảnh nhà theo yêu cầu đã làm rõ.

## Python

| Thành phần                     | Chức năng                                                                 |
| ------------------------------ | ------------------------------------------------------------------------- |
| prepare.normalize / clean      | Chuẩn hóa tên cột; kiểm tra trùng, giá, diện tích, năm bán                |
| prepare.make_split             | Chia 80/20, seed 42: 2.344 train / 586 test                               |
| HousingImputer.fit / transform | Học từ train; thiếu khác với số 0 xác nhận không có tiện ích              |
| model.pipeline                 | Imputer → scaler/one-hot → Ridge                                          |
| model.cv_evaluate              | Fit lại preprocessing trong từng fold train; chọn alpha bằng log RMSE     |
| model.coefficient_rows         | Hệ số và bootstrap interval để phân tích trong report                     |
| model.metrics / group_metrics  | Các sai số hồi quy và nhóm lỗi trong report, không phải biểu đồ giao diện |
| enrich_properties.run          | Ghép 82 trường và một giao dịch thật bằng ID; không tạo lịch sử mua bán   |

Ridge tối thiểu hóa tổng bình phương lỗi log cộng alpha nhân tổng bình phương hệ số. Alpha 10 được chọn từ grid 0.01, 0.1, 1, 10, 100 bằng CV train. Bootstrap 1.000 lần giữ preprocessing và alpha cố định; không phải khoảng dự đoán giá của từng căn. Code các mô hình dự đoán khác đã được bỏ.

## JavaScript không phụ thuộc DOM: core.js

| Hàm                              | Cách hiểu                                                                         |
| -------------------------------- | --------------------------------------------------------------------------------- |
| summary / median / quantile      | Thống kê giá thật; nhóm rỗng trả null                                             |
| filterRecords                    | Điều kiện AND giữa khu vực, phòng ngủ, giá, chất lượng, diện tích                 |
| yearlyPriceSummary               | Nhóm YearSold 2006–2010, tính tổng SalePrice / n; năm rỗng có mean=null           |
| comparableHouses                 | Loại căn đang xem; lọc cửa sổ giá; sắp chênh giá → chênh diện tích → ID; tối đa 6 |
| amenityComparison                | Dùng facts gốc để phân biệt Có / Không / Chưa có thông tin cho 7 tiện ích         |
| neighborhoodSummary              | Trung vị/trung bình/n theo khu vực, sắp giảm theo trung vị                        |
| designVector / predictLog        | Tái tạo chuẩn hóa và one-hot của đúng một Ridge                                   |
| featureDistribution              | Histogram giá quan sát                                                            |
| modelMetrics / coefficientEffect | Đối chiếu thống kê và đơn vị cho kiểm chứng/report; không tạo panel mô hình       |

Giá giống nhau không có nghĩa các thuộc tính giống nhau. Chức năng cùng giá là tìm kiếm mô tả theo giá giao dịch thật, không phải clustering hoặc một model thứ hai.

## D3: charts.js

Chỉ còn renderScatter, renderYearlyPrices, renderNeighborhood, renderDistribution và renderAmenityComparison. scaleLinear ánh xạ giá/diện tích/năm; scaleSequential mã hóa chất lượng; scaleBand chia ô các nhà và tiện ích. Data join theo ID/key với enter/update/exit giữ đúng phần tử khi đổi filter. brushX trên dải dưới scatter lọc khoảng diện tích. d3.line ngắt ở năm thiếu dữ liệu. Matrix hiện cả chữ, số liệu, tooltip bàn phím và bảng thay thế.

## Điều phối: app.js

`init` tải JSON qua `loadDashboard`, khởi tạo estimator và property panel, tạo option rồi gắn event. `update` lọc một lần và gọi các hàm render thống kê, biểu đồ và hồ sơ. `selectHouse` lưu ID, mở hồ sơ và đánh dấu điểm đang chọn. `bindFilterControls` và `bindComparisonControls` giữ riêng các sự kiện của bộ lọc và cửa sổ so sánh.

## Hồ sơ: profile.js

`createPropertyPanel` tạo một Map tra cứu ID. Phương thức `render` lấy căn đang chọn, gọi `renderHeader`, `renderOverview`, `renderRecordedSale`, `renderSourceAttributes`, rồi tìm `comparableHouses` và tạo ma trận/bảng tiện ích. `renderComparisonTable` gắn nút Open cho căn khác. Đổi scope sang All source sales có thể mở căn ngoài bộ lọc; giao diện ghi rõ và giữ nguyên chart filters.

## Form ước tính: estimator.js

`createEstimator` nhận bộ tham số Ridge đã xuất. `createInput` tạo input số hoặc select; `buildForm` điền đủ 18 đặc trưng từ căn đang chọn. `submitScenario` đọc dữ liệu, kiểm tra hữu hạn, gọi `predictLog` rồi `Math.exp` để ra USD. `showHouse` chỉ dựng lại khi đổi căn, vì vậy đổi cửa sổ so sánh không làm mất giá trị đang sửa. `reset` xóa căn trong form và đóng panel khi Reset all filters.

Không train lại khi chỉnh form, không đổi giá giao dịch thật hoặc anchor so sánh. Đây là ước tính theo mẫu lịch sử, không phải dự báo thị trường tương lai.

## Các file hỗ trợ và About

- `dom.js`: định dạng USD/số, tìm element, tạo ô/bảng bằng textContent.
- `data.js`: `loadDashboard` đọc JSON nhúng nếu mở bản offline; nếu không thì tải dist/data/dashboard.json qua HTTP.
- `labels.js`: tên dễ hiểu cho mã kiểu nhà, loại giao dịch và 18 input.
- `scripts/templates/about.html`: nội dung dễ sửa của About this project, gồm giới thiệu, vai trò, dữ liệu và giải thích 11 nhóm feature trên index.html.
- `scripts/build_about.py`: ghép template với ghi chú phân tích gốc thành dist/about.html.
- `scripts/make_preview.py`: ghép các module, CSS, D3 và JSON thành file xem offline. Không sửa trực tiếp file sinh ra này.

Mã JavaScript/HTML/CSS dùng 2 dấu cách và Prettier; Python dùng 4 dấu cách và Black. `npm run format:check` và `python -m black --check scripts tests` kiểm tra quy ước. Dữ liệu gốc và thư viện D3 bên thứ ba giữ nguyên.

## Các điểm cần trả lời đúng

- Giá năm: theo năm bán, không phải năm xây. Trung bình giá các giao dịch khác nhau không phải tăng giá cùng một căn.
- Tiện ích: lấy facts gốc, không dùng số điền thiếu cho model để khẳng định có tiện ích.
- Một PID chỉ có một giao dịch nguồn; không có ảnh nhà hoặc lịch sử chủ sở hữu đầy đủ.
- R² 0,9121 không phải accuracy 91,21%; MAE không phải sai số tối đa.
- Chỉ một Ridge; không có phần so sánh model hoặc các renderer đã yêu cầu xóa.
