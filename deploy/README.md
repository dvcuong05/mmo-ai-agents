# HIVE trên máy dùng chung

Bản triển khai dành riêng cho mmo.kynangso.com. Không thay đổi Nginx hay tạo DNS trỏ tới IP máy chủ. Giữ kín email, AUD, token và khóa OAuth. Chỉ nhánh chạy Docker bật xác thực Access bắt buộc. Không chạy app.py trực tiếp trên server.

## Máy chủ

Dùng Docker Compose. Đặt bản sao Dockerfile, compose.yaml, .dockerignore, .gitignore, app.py, engine.py, access_gate.py và index.html trong /opt/hive-mmo (root, 0700). Các file ứng dụng cần đọc được bởi UID 21787 trong image. Chạy một lần khi cài mới, không ghi đè dữ liệu cũ.

~~~bash
cd /opt/hive-mmo
install -d -m 700 -o 21787 -g 21787 state
install -d -m 750 -g 21787 config
install -d -m 700 secrets
docker compose up -d --build hive
~~~

Cài deploy/activate.py thành /opt/hive-mmo/activate thuộc root, mode 0700. Container app nghe 127.0.0.1:8787 bên trong network namespace riêng. Tunnel dùng chung namespace này. Hai container có UID và mount riêng. Health check xác nhận yêu cầu không có phiên luôn nhận 403. Không có cổng publish. Thử xác thực ngoại tuyến từ thư mục repo sau khi build image bằng lệnh sau.

~~~bash
docker run --rm -i --network none --read-only --tmpfs /tmp hive-local:access python - <deploy/check_gate.py
~~~

## Kích hoạt

1. Lấy team name ở Zero Trust → Settings. Tạo Google OAuth Web application theo [Cloudflare Google](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/google/). Khai báo origin https://TEAM.cloudflareaccess.com và callback https://TEAM.cloudflareaccess.com/cdn-cgi/access/callback. Đưa client ID và secret vào Integrations → Identity providers → Google, chọn Test.
2. Trong Access controls → Access settings, cho phép [Independent MFA](https://developers.cloudflare.com/cloudflare-one/access-controls/access-settings/independent-mfa/). Giữ nguyên chính sách của các ứng dụng khác. Đăng ký khóa bảo mật hoặc ứng dụng TOTP ở App Launcher.
3. Tạo [ứng dụng Access](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/) Self-hosted cho toàn bộ mmo.kynangso.com. Chỉ chọn Google. Allow duy nhất email chủ sở hữu. Bắt buộc Independent MFA trên ứng dụng HIVE theo [hướng dẫn MFA](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/mfa-requirements/). Không bật Bypass. Lấy Application Audience (AUD) tag.
4. Tạo [tunnel riêng](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/create-remote-tunnel/) tên hive-mmo, lấy phần token sau --token. Không chạy lệnh cài trên host. Qua SSH chạy sudo /opt/hive-mmo/activate. Nhập team name, email, AUD và token ẩn. Token chỉ gắn vào container tunnel, cấu hình Access chỉ gắn vào app.
5. Khi tunnel Healthy, thêm route Published application cho mmo.kynangso.com, HTTP tới 127.0.0.1:8787, đặt HTTP Host Header là mmo.kynangso.com. Bật Protect with Access với đúng team và AUD. Không tạo bản ghi A hoặc sửa DNS của website khác.
6. Kiểm tra cửa sổ riêng tư chuyển hướng đăng nhập cả / và /api. Thử tài khoản được phép, MFA, thao tác ghi và kiểm tra tài khoản khác bị chặn. Nếu gặp lỗi hãy giữ nguyên xác thực. Xem trạng thái tunnel, Host, email, team, AUD và nhật ký Access.

## Vận hành

Từ /opt/hive-mmo dùng docker compose --profile edge ps. Để ngắt đường truy cập chạy docker compose --profile edge stop tunnel. Để dừng toàn bộ HIVE chạy docker compose --profile edge stop. Không xóa state. Khi tạo lại app cần tạo lại tunnel cùng namespace. Sau khi thay token bằng dashboard, chạy lại activate. Giới hạn RAM và CPU theo compose.yaml. SQLite nằm trên đĩa host, chưa có quota riêng hoặc sao lưu mã hóa tự động. Kiểm tra dung lượng, cập nhật image định kỳ và thử khôi phục trước khi dùng dữ liệu tài chính. Không gắn Docker socket, khóa SSH, ví hoặc thư mục site khác.
