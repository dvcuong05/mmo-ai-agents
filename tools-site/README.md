# Kỹ Năng Số Tools

Giao diện Anh và Việt. Không đăng nhập, không gửi tệp về backend. Tệp tĩnh trong public/. Không nhúng API, khóa hoặc liên kết quản trị HIVE. Các URL dùng #compare, #clean, #json, #profit và #break. Công cụ miễn phí, chưa thu tiền.

- Hai danh sách dùng mỗi dòng làm một giá trị, không dùng tiêu đề. Tối đa 100.000 dòng mỗi bên. Đối chiếu cả số lần xuất hiện.
- Dữ liệu UTF-8 tối đa 2 MB mỗi ô. Với Excel hãy sao chép cột hoặc xuất CSV. Không hỗ trợ XLSX trực tiếp. CSV/TSV cần tiêu đề và số cột đều nhau. Tối đa 500 cột và 250.000 ô.
- JSON nhận mảng object. Đặt mã dài và số chính xác cao trong chuỗi. Bản xem trước hiển thị tối đa 40 dòng. File CSV tải về gồm toàn bộ hàng đang lọc, có BOM. Chuỗi giống công thức được thêm dấu nháy đơn khi xuất.
- Hai công cụ kinh doanh tính theo giả định trước thuế, không đổi tỷ giá. Chỉ lưu lựa chọn ngôn ngữ trong trình duyệt. Mở lại trang sẽ xóa bản nháp của công cụ.

## Triển khai

Từ thư mục riêng mode 0700 dưới quyền root, sao chép các file triển khai gồm public/, nginx.conf, compose.yaml, .dockerignore, Dockerfile và activate. Cấp quyền 0700 cho activate. Giữ nguyên thư mục secrets nếu đã tồn tại.

~~~sh
docker compose --profile edge config -q
docker compose up -d --build --wait tools
~~~

Tạo Cloudflare Tunnel mới tên kns-tools. Dùng ./activate ở terminal SSH tương tác, chỉ nhập Tunnel Token dành riêng cho Tools. Tạo route public tới http://127.0.0.1:8790 với Host header tools.kynangso.com. Đây là loopback bên trong network namespace chung của hai container Tools. Không xuất port ra host. Không chạy chung dự án Compose với HIVE. Khi thay container tools phải tạo lại tunnel tương ứng.

~~~sh
docker compose --profile edge ps
docker compose --profile edge stop tunnel
~~~

Lệnh thứ hai chỉ dùng khi cần ngắt truy cập Tools. Chạy node test_data.js để kiểm tra các hàm xử lý dữ liệu. Không cần Node trong container sản xuất.
