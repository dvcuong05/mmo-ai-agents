# HIVE · Đăng nhập riêng qua Cloudflare Tunnel

Chỉ bản Docker production áp dụng đăng nhập. Bản chạy trực tiếp bằng python3 app.py dành cho phát triển cục bộ, không nối bản đó với Tunnel. Không dùng Google OAuth hay Cloudflare Access cho HIVE. Mật khẩu là yếu tố đăng nhập duy nhất sau kích hoạt.

## Cài đặt

Dùng một thư mục riêng root:root mode 0700 ngoài repo. Các lệnh dưới chạy với quyền root từ thư mục triển khai. Sao chép Dockerfile, .dockerignore, .gitignore, compose.yaml, services.py, pipeline.py, auth.py, login.html, app.py, engine.py và index.html. Đặt quyền đọc 0644 cho các file ứng dụng được COPY vào image. Cài deploy/activate.py thành ./activate mode 0700. Không đưa dữ liệu thật vào Git.

~~~bash
install -d -m 700 -o 21787 -g 21787 state
install -d -m 750 -g 21787 config
install -d -m 700 secrets
read -r -p 'Owner email: ' owner
printf '%s\n' "$owner" >config/owner
chown root:21787 config/owner
chmod 440 config/owner
docker compose up -d --build --wait hive
~~~

Máy chủ đọc email duy nhất từ config/owner. Dữ liệu nghiệp vụ nằm ở state/team.sqlite. Mật khẩu được băm bằng Argon2id trong state/auth.sqlite, cùng cơ sở dữ liệu với mã kích hoạt và mã phiên đã băm. Không ghi đè những file này khi cập nhật. Không dùng chung thư mục với container khác.

## Kết nối Cloudflare

1. Trong [Networking → Tunnels](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/create-remote-tunnel/) tạo tunnel riêng quản lý từ dashboard. Chạy ./activate tunnel qua SSH tương tác. Dán riêng Tunnel Token vào lời nhắc ẩn. Không chạy lệnh cài đặt mặc định trên host. Chờ tunnel Healthy.
2. Thêm Published application route cho mmo.kynangso.com, mọi đường dẫn, HTTP tới 127.0.0.1:8787, HTTP Host Header mmo.kynangso.com. Không bật Protect with Access. Container cloudflared chia sẻ network namespace với hive. Không mở port host hoặc cấu hình Nginx.
3. Không cache hostname này. Giữ các header CF-Connecting-IP và X-Forwarded-Proto của Cloudflare. Cần HTTPS từ trình duyệt. Thiếu header hợp lệ sẽ nhận 403. Kiểm tra trang đăng nhập tại / và HTTP 401 tại /api trong cửa sổ riêng tư. Không thay đổi chính sách toàn zone hoặc ứng dụng khác khi gặp xung đột.
4. Chủ sở hữu tự chạy ./activate setup qua SSH. Dùng mã trong 15 phút tại https://mmo.kynangso.com/setup cùng email đã cấu hình và mật khẩu riêng dài 15–128 ký tự. Mã dùng một lần, sinh lại sẽ vô hiệu mã trước. Không gửi mật khẩu hoặc mã qua chat.
5. Kiểm tra đăng nhập, đăng xuất và truy cập /api sau đăng xuất. Một phiên hoạt động tại một thời điểm. Sau 30 phút không thao tác hoặc sau 12 giờ phải đăng nhập lại. Polling tự động không kéo dài phiên.

## Quản trị

- ./activate reset tạo mã đặt lại trên SSH, thu hồi phiên hiện tại. Mật khẩu cũ còn dùng được tới khi đặt mật khẩu mới thành công ở /setup.
- ./activate history xem 40 sự kiện xác thực gần nhất theo giờ Việt Nam. Lưu tối đa 2.000 bản ghi. Sau 5 lỗi liên tiếp trên một IP, thời gian chờ tăng từ 5 đến 300 giây. Giới hạn chung 40 lỗi/phút.
- docker compose --profile edge ps kiểm tra trạng thái. Health check thử yêu cầu bị từ chối khi thiếu thông tin proxy. Dùng docker compose --profile edge stop tunnel để ngắt kết nối Internet. Sau khi tạo lại container hive, tạo lại container tunnel để ghép đúng network namespace.
- Trước khi nâng cấp, dừng riêng hai service của dự án rồi sao lưu state và config vào nơi an toàn. Thư mục ẩn không thay thế phân quyền hay mã hóa. Không cấp Docker socket, ví hoặc khóa SSH cho worker.

Chạy kiểm thử từ repo sau khi build image.

~~~bash
python3 -m unittest
docker run --rm -i --network none --read-only --memory 256m --tmpfs /tmp hive-local:phase2 python - <deploy/check_auth.py
~~~

## Kết nối Freelancer qua SSH

Cài deploy/freelancer.py thành ./freelancer, mode 0700, cùng thư mục bản triển khai HIVE có engine.py và pipeline.py. Cần Python 3.11+ và systemd-creds. Không cài trong tools-site. Đọc [hướng dẫn token cá nhân](https://developers.freelancer.com/docs/authentication/personal-access-tokens) trước khi cấp. Chỉ một token cá nhân hoạt động trên mỗi môi trường. Không thay token đang được dịch vụ khác dùng.

1. Đăng nhập [Live Developer Settings](https://accounts.freelancer.com/settings/develop) và tạo Personal Access Token cho chính tài khoản của mình. Nếu có chọn scope, chỉ chọn basic và fln:user_information theo [tài liệu self](https://developers.freelancer.com/docs/users/authenticated-users). Phạm vi thực của PAT có thể rộng hơn thao tác của công cụ.
2. Chạy ./freelancer connect qua terminal SSH tương tác và dán bí mật tại lời nhắc ẩn. Kiểm tra tên tài khoản trước khi xác nhận y. Script chỉ gọi GET self với jobs=true. Token xác thực thành công được mã hóa bằng khóa host của systemd-creds trong secrets/freelancer.cred. Root trên máy vẫn có thể giải mã. Token không được mount vào HIVE hay Tools.
3. ./freelancer status kiểm tra lại danh tính và số kỹ năng. ./freelancer match xếp lại các dự án công khai qua bộ lọc HIVE theo các kỹ năng trong hồ sơ, in liên kết ra terminal. Chạy theo yêu cầu, không đồng bộ dashboard. Không ghi lịch sử dự án hoặc thông tin tài khoản vào database.
4. ./freelancer disconnect xóa bản token trên máy. Thu hồi ở Freelancer để chấm dứt quyền truy cập hoàn toàn. Chạy lại connect khi token hết hạn.

Không tự đấu thầu, nhắn tin hoặc thao tác tài chính. Xem [quy định tích hợp](https://developers.freelancer.com/docs/api-overview/types-of-integrations).
