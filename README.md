# HIVE · MMO AI Agents

Bản thử nghiệm dành cho một người vận hành trên máy cá nhân. HIVE tìm việc từ [Remote OK](https://remoteok.com), chuẩn bị tài liệu, mô phỏng giao dịch và tổng hợp kết quả. Mọi thao tác nộp đơn, xuất bản, thanh toán và liên hệ đối tác đều do chủ sở hữu thực hiện. Không có cam kết lợi nhuận.

## Khởi động

Cần Python 3.11+ và curl trong PATH. Không cần cài thư viện Python ngoài.

~~~bash
git clone https://github.com/dvcuong05/mmo-ai-agents.git
cd mmo-ai-agents
python3 -m unittest -v
python3 app.py
~~~

Mở [dashboard](http://127.0.0.1:8787). Lượt đầu tự chạy khi chưa có dữ liệu. Giữ tiến trình hoạt động để chạy mỗi 6 giờ kể từ khi lượt trước kết thúc. Lịch kiểm tra mỗi 30 giây, bỏ qua lượt trùng trong cùng tiến trình. Nút **Tạm dừng** ngăn công việc tiếp theo, tác vụ đang chạy có thể hoàn thành. Dùng Ctrl+C để tắt.

1. Vào **Cấu hình**, thay từ khóa mẫu bằng kỹ năng của bạn, nhập giả định giá vốn, giá bán và phí. Chọn **Chạy ngay**.
2. Vào **Cơ hội**, xem bài gốc, kiểm tra thời hạn và địa bàn. Chọn **Phù hợp** hoặc **Bỏ qua**, chọn lại để xóa đánh giá. Tin cũ được lưu và có thể hết hạn. Kiểm tra nội dung, điền thông tin thật trước khi tự gửi.
3. Vào **Sản phẩm** để xem bản mới nhất và tải về. Ví dụ chạy công cụ tải từ Forge bằng `python3 margin.py`, nhập `120000 199000 10` để nhận 59100 VND trước các chi phí khác.
4. **Thu chi** chỉ nhập khoản đã xảy ra. Sửa sai bằng bút toán ngược có ghi lý do. **Báo cáo ngày** tính trực tiếp từ lịch sử và sổ theo GMT+7. Chỉ số hoạt động đếm từng bản ghi worker, gồm cả xử lý lô và tổng kết. Ngày hôm nay cập nhật theo dữ liệu đã tải. Chưa gửi báo cáo ra ngoài.

## Cách hoạt động

| Worker | Dữ liệu và giới hạn |
| --- | --- |
| Scout | Đọc nguồn công khai, loại trùng theo ID. Mỗi từ khóa trùng trong tiêu đề, nhãn hoặc địa bàn cộng 5 điểm. Mỗi nhãn cộng tổng đánh giá ±1 từ các tin có cùng nhãn, giới hạn ±3 mỗi nhãn. |
| Pitch | Chọn tối đa 12 tin có điểm dương chưa soạn và chưa bị bỏ qua. Chia thành lô 4, tạo tối đa 3 worker song song dùng cùng hàm soạn thảo rồi giải phóng. |
| Forge | Xuất mã Python tính lãi theo đơn từ hàm đã kiểm thử. |
| Ink và Bridge | Tạo bài mẫu và thư hợp tác dựa trên kịch bản bán hàng. |
| Market | Tính lãi đơn hàng giả định và ngưỡng chi quảng cáo. |
| Orbit | Đọc giá BTC/USD từ Coinbase, bỏ qua dữ liệu quá 15 phút hoặc lặp. Bắt đầu 1.000 USD giả lập, mua tối đa 100 USD lúc đầu hoặc khi giảm trên 2% so với mẫu trước, bán hết khi tăng trên 2%, giả định phí 0,1%. Không kết nối ví. |
| Shield | Kiểm tra ba quy tắc loại dữ liệu riêng tư khỏi Git. Không quét bên thứ ba. |

Học ở đây là thay đổi điểm theo phản hồi. Nhân bản là dùng lại kỹ năng soạn thảo trong các luồng giới hạn. Hệ thống chưa tự huấn luyện, tự sửa mã hoặc tạo tài khoản.

### Soạn bằng AI cục bộ

Mặc định Pitch dùng mẫu. Nếu đã có Ollama chạy trên 127.0.0.1:11434 và mô hình cục bộ, đặt biến `OLLAMA_MODEL` thành tên mô hình đã cài trước khi chạy app. Chỉ các tin chưa có thư mới dùng cấu hình mới. Pitch chuyển tiêu đề, công ty, địa bàn và nhãn đến mô hình. Khi kết nối lỗi sẽ dùng mẫu dự phòng. Nội dung do mô hình sinh chỉ hiển thị dạng văn bản. Kiểm tra mọi thông tin trước khi dùng.

### Vận hành và dữ liệu

- `app.py` phục vụ giao diện, API và bộ lập lịch. `engine.py` quản lý SQLite và các worker. Lỗi từng worker được ghi riêng, xem **Lịch sử** khi nguồn mạng lỗi.
- Máy chủ chỉ lắng nghe loopback. Không có đăng nhập. Chỉ chạy trên máy tin cậy, không mở cổng ra internet. Chạy một tiến trình cho mỗi cơ sở dữ liệu.
- Tắt ứng dụng trước khi sao lưu hoặc khôi phục thư mục `data/`. SQLite lưu văn bản thu chi, lịch sử và các bản nháp dạng rõ. Không nhập khóa, mật khẩu hoặc thông tin thanh toán. Dữ liệu không tự xóa. API tải toàn bộ lịch sử nên cần phân trang trước khi tăng quy mô.
- Kiểm thử dùng SQLite trong bộ nhớ và nguồn giả lập. Không cần tài khoản hay khóa API.

Xem [kế hoạch và tiêu chí mở rộng](PLAN.md).

Xem [hướng dẫn Docker, đăng nhập và Cloudflare Tunnel](deploy/README.md) khi triển khai trên máy chủ riêng.
