# Twofold

Ghép ảnh tiệc (cưới, sinh nhật) thành bài đăng, carousel liền mạch và album in. Chạy offline trên máy Mac.

## Cài đặt

**Yêu cầu**

| | |
|---|---|
| Máy | Mac chip Apple (M1 trở lên). Không chạy trên Mac chip Intel và Windows |
| macOS | 13 trở lên |
| Apple Vision | macOS 15 trở lên chấm cả thẩm mỹ lẫn khuôn mặt. macOS 13 và 14 chỉ chấm khuôn mặt, nên số sao có thể khác nhau giữa các máy |

**Các bước**

1. Mở `Twofold-1.1.0.dmg`, kéo **Twofold** vào thư mục **Applications**.
2. Bấm đúp Twofold trong Applications. macOS sẽ chặn, vì app không đăng ký với Apple. Bấm **Xong** (Done), đừng bấm chuyển vào Thùng rác.
3. Vào **Cài đặt hệ thống > Quyền riêng tư & Bảo mật** (System Settings > Privacy & Security), kéo xuống dưới, bấm **Vẫn mở** (Open Anyway) cạnh dòng nhắc tới Twofold, rồi nhập mật khẩu máy.
4. Khi macOS hỏi quyền mở thư mục ảnh, bấm **Cho phép** (Allow). Lỡ từ chối thì bật lại ở **Quyền riêng tư & Bảo mật > Tệp và thư mục**.

Bước 2 và 3 chỉ làm một lần, từ lần sau bấm đúp là mở.

**Chuyển dự án sang máy khác:** chép cả thư mục dự án và thư mục ảnh, rồi bấm **Open Project**. Không thấy ảnh thì bấm **Locate** để chỉ lại chỗ. API key không đi theo dự án, phải nhập lại trên từng máy.

App không mở được thì gửi file `~/.twofold/nhat_ky.txt` để tìm lỗi (trong Finder bấm ⇧⌘G rồi dán đường dẫn).

## Dùng

Giao diện mặc định là tiếng Anh. Đổi sang tiếng Việt trong **Preferences** (nút góc trên bên phải). Nút **?** mở hướng dẫn cho từng bước ngay trong app.

Lần đầu mở, app cho chọn ngôn ngữ rồi đi qua phần làm quen 6 bước, khoảng một phút. Bỏ qua được từng bước nhưng phải đi hết mới vào app. Xem lại bằng nút **?**, chọn **Replay the Tutorial**.

1. **Import:** chọn thư mục ảnh, tên dự án, ngày, sản phẩm (Social hoặc Album) và số bài. Bấm **Import**.
2. **Library:** app chọn sẵn ảnh và chia vào Decor, Backdrop, Ceremony, Party. Bấm ảnh để chọn hoặc bỏ chọn, kéo ảnh lên tên bộ sưu tập để chuyển.
3. **Layout:** app dàn sẵn, bạn đổi tùy ý.
4. **Export:** đánh dấu sản phẩm rồi bấm **Export**.

Logo ở màn hình mở và trên Dock tự đổi theo ngày lễ Việt Nam, cả dương lịch và âm lịch. Tắt trong **Preferences**. Biểu tượng trong Finder không đổi.

Ảnh gốc chỉ được đọc, không bị sửa, di chuyển hay xóa.

## Chỉnh bố cục

- **Bấm một lần** để chọn khung, không làm đổi ảnh. **Bấm đúp** ảnh thứ hai để đổi chỗ với ảnh đang chọn. Kéo ảnh này thả lên ảnh kia cũng đổi chỗ.
- **Thay ảnh:** chọn khung, bấm đúp ảnh ở dải ảnh bên dưới.
- **Màn hình Dàn trang:** bên trái là danh sách trang, ở giữa là một trang lớn (**Show All Pages** để xem tất cả), bên phải là bảng chọn. Chưa bấm gì thì bảng hiện kiểu cho cả trang; bấm một ảnh thì hiện khung cho ảnh đó; bấm một dòng chữ thì hiện phần chỉnh chữ. **‹ Whole Page** đưa về kiểu trang.
- **Xem thử:** để chuột lên một kiểu hoặc một khung nửa giây thì trang hiện thử, chưa đổi gì. **Hold to See the Original** cho xem trang lúc chưa trang trí.
- **Gợi ý kiểu:** mỗi trang có ba kiểu gợi ý. **Style Every Page for Me** đặt kiểu hợp cho mọi trang một lần.
- **Số ảnh mỗi trang:** nút − và + ở mục Number and Arrangement of Photos.
- **Mẫu bố cục:** bấm hình mẫu cũng ở mục đó.
- **Đổi kích thước khung:** chọn khung rồi kéo cạnh, hoặc kéo góc để giữ nguyên tỉ lệ, khung kế bên đi theo. Giữ ⌥ để chỉ đổi khung đó. 
- **Di chuyển ảnh:** chọn ảnh rồi kéo nút tròn ở mép dưới, hoặc giữ ⌘ và kéo bên trong khung. Đường xanh hiện ra khi thẳng hàng.
- **Trang trắng:** bấm Add Blank Page ở mục Add, Delete, Move Pages, kéo ảnh từ dải bên dưới thả vào trang. Khung nằm đúng chỗ thả, theo tỉ lệ ảnh. Giữ ⌥ để đặt đè lên ảnh khác.
- **Chia khung, bỏ ảnh:** Split Vertical, Split Horizontal, Remove Photo (phím Delete).
- **Vùng cắt:** kéo bên trong khung đang chọn, dùng thanh Zoom, Reset Crop để trả về.
- **Mẫu của tôi:** bố cục bạn tự chỉnh được nhớ lại khi lưu hoặc xuất, hoặc khi bấm Save to My Layouts. Nhích chút ít thì vẫn là một mẫu. Mỗi mẫu là một file trong thư mục `My Layouts`, nằm cạnh các dự án (mặc định `Pictures/Twofold`). Cập nhật hay cài lại app không mất. Đổi máy thì chép cả thư mục Twofold.
- **Viền:** chọn ảnh, chỉnh Width, Color, Even hoặc Polaroid ở mục Width and Color. Width về 0 là bỏ viền. Kéo nút tròn ở mép trên của ảnh cũng đổi độ dày. Áp dụng được cho cả trang hoặc mọi trang.
- **Hình khung:** chọn khung rồi bấm một khung ở bảng bên phải: chữ nhật, bầu dục, tem, giấy xé, cài góc, bo góc, tròn, vòm, góc lõm, mề đay, chỉ mảnh, hai đường chỉ, bo giấy Pháp, khoét bo, mép răng, phim 120, phim 35 mm ngang, dọc hoặc khoanh đỏ, vòm nhọn, vòm bậc, vai cong, tám cạnh, hoa bốn cánh, góc hoa, vòng lá, ren giấy, giấy dập nổi, mép lượn, băng dính, khung dương bản, ảnh lấy liền ngang hoặc vuông (ba hình cuối giữ tỉ lệ thật, chỉ đổi được màu). Với vòm, góc lõm, mề đay và chỉ mảnh, Width và Color ở mục Border là độ dày và màu của đường chỉ. Khung phim 35 mm chia ra thì thành một dải liền, kéo nút tròn là dời cả dải (giữ ⌥ để dời một khung). Đổi sang mẫu bố cục khác thì các khung về lại chữ nhật.
- **Họa tiết nền:** mở Background Pattern ở cột trái, dưới Background: 61 họa tiết chia năm nhóm (da và vải, cưới người Hoa, cưới thuần Việt, cưới Âu phục, gạch bông), mỗi họa tiết có 3 đến 5 bộ màu gợi ý. Đổi được từng màu; khi bật Match other colors, các màu còn lại tự đổi theo tam giác màu (cách nhau 120 độ), riêng màu lá và cành giữ nguyên. Kéo trên vòng màu để đổi cả bộ. Shared là nền chung của dự án, This Page là nền riêng của trang đang chọn. Hình vẽ nguồn nằm ở `ve_hoa_tiet/`.
- **Trang hoài cổ:** mục Vintage Pages with Many Photos có bảy trang làm sẵn (ảnh mép răng, tem, cài góc, phim, bản rọi thử) kèm nền da hoặc giấy và đen trắng. Đặt xong thì sửa như trang thường. Danh sách ở `app/hoai_co.py`.
- **Bìa album:** trong sản phẩm Album, bấm Choose Cover ở cột trái: da dập chìm, da khoét cửa sổ ảnh, vải lanh ép kim, nhung khung bầu dục, mica trong, hai chất liệu, ảnh bọc trọn bìa, gỗ khắc laser. Sửa tên, ngày, màu chất liệu, cách làm chữ, ảnh và kiểu chữ. Hình trên màn hình là mô phỏng. Khi xuất album, thư mục `cover` có hình cho cặp đôi xem, file chữ vector (PDF, 100% K) hoặc file ảnh, nhãn, tấm bọc cho xưởng, và `cover.txt` ghi kích thước. Khổ bìa đang lấy bằng khổ trang; bề dày gáy và mép gấp cần hỏi xưởng.
- **Grid Instagram:** trong sản phẩm Instagram, bấm Arrange Nine Posts ở cột trái. Bốn kiểu: một ảnh trải ba ô, bàn cờ màu và đen trắng, mỗi hàng một chủ đề, cùng một lề trắng. Bấm một ô rồi bấm ảnh để thay. Khi xuất, thư mục `grid` có chín ảnh 1080x1440 đánh số theo thứ tự đăng (`grid_1` đăng trước) và một hình xem trước.
- **Đen trắng:** Soft (mềm), Bold (đậm, nhiều hạt), Warm (ngả ấm). Bấm Color hoặc phím B để về màu. **Apply to Whole Page** áp cho cả trang. Chỉ đổi trên bản ghép, ảnh gốc vẫn giữ màu.
- **Tách nền:** chọn ảnh, bật nút ở nhóm Cut Out & Text Behind (mặc định tắt). Bật rồi thì dùng được **Color Person, B&W Background** (người giữ màu, nền đen trắng) và tám mẫu chồng lớp có chữ nằm sau người. Mẫu Around Photo không cần tách. App dùng Apple Vision ngay trên máy: macOS 14 trở lên cho mép gọn hơn, macOS 13 chỉ tách được người. Khăn voan mỏng và tóc bay nên xem kỹ mép trước khi in.
- **Xem lại ảnh màu:** khi ảnh đang đen trắng, nhấn giữ **Hold to See Color**, thả ra là về như cũ.
- **Chép kiểu khung:** Copy Style (⌥⌘C) lấy hình khung, viền và đen trắng của khung đang chọn. Paste Style (⌥⌘V) dán vào khung khác, ở trang nào cũng được. To Page dán cho cả trang.
- **Phong cách:** Plain, Clean, Magazine, Classic, Old Album, Polaroid, Scrapbook. Một lần bấm đổi viền, hình khung và đen trắng của trang đang mở, vị trí khung giữ nguyên. **Use … on Every Page** áp cho mọi trang hình. Đổi mẫu bố cục sau đó thì trang vẫn giữ phong cách. Danh sách phong cách nằm ở `PHONG` trong `app/dan_trang.py`.
- **Xem thử như trên điện thoại:** bấm hình điện thoại dưới trang để vuốt xem bài đăng từng slide. Bài và slide chia đúng như lúc xuất. Album không có nút này.
- **Chữ tự thêm:** bấm Add Text dưới trang, tối đa 100 chữ mỗi trang. Kéo để dời, kéo góc để đổi cỡ, kéo nút tròn để xoay. Chỉnh được font, màu, giãn chữ, giãn dòng, viền, bóng, độ mờ và uốn theo cung, sóng, vòng tròn, vòm, trái tim, khung chữ nhật hay nằm trong hình tròn. Chữ có sẵn của mẫu cũng dời, xoá, đổi kiểu được, trừ trang chồng lớp và chữ in trên khung.
- **Lớp:** mục Order, Front to Back liệt kê mọi ảnh và chữ của trang, hàng trên nằm trước. Kéo để đổi thứ tự, ẩn, khoá, nhân đôi, xoá. Tối đa 100 ảnh mỗi trang.
- **Trang chữ:** bấm một trong mười lăm phong cách ở mục With Names and Date để trang đang mở thành trang tên, lời hứa, mở chương hoặc chú thích, rồi gõ chữ ngay ở bảng đó. Add Text Page thêm một trang chữ riêng. Khi giao diện là tiếng Việt, app xem ảnh trên trang và đặt sẵn một câu hợp cảnh; không ưng thì sửa thẳng, hoặc bấm Suggest Text để chọn trong hơn 3000 câu có sẵn, giọng trang trọng hoặc dí dỏm. Trang Báo in và Trang tạp chí có kho riêng: bài báo ngắn kèm tên báo, tít kèm dòng dẫn. Mục Lettering có các font hợp với phong cách đó. App tự lo cỡ và vị trí. Chữ mẫu mờ không được xuất. Phóng sự (17 mẫu), Cụm ảnh (6 mẫu) và Trang đôi (9 mẫu, cho album và carousel) đổi ngay trang đang mở thành mẫu nhiều ảnh có chữ, bấm hình nhỏ để chọn mẫu. Khung có chữ (7 mẫu: ảnh trong con số ngày cưới, giấy can, vé, phong bì có dấu sáp, khung dương bản, dải photobooth, ảnh hiệu xưa) và Nền họa tiết (16 mẫu, có sẵn viền và nền da, vải, caro, sọc, chấm bi, hoa văn) cũng đổi ngay trang đang mở, kèm nền riêng đổi được như nền thường. 115 bộ font đi kèm đều theo giấy phép SIL OFL 1.1, xem `app/kieu_chu/GIAY_PHEP.txt`.
- **Trang:** thêm, thêm trang trắng, chuyển lên, chuyển xuống, xóa ở mục Add, Delete, Move Pages.
- **Hoàn tác** ⌘Z, làm lại ⇧⌘Z, tối đa 60 bước.

## Thư mục dự án

```
2026-12-12_Nhan-Thu/
    2026-12-12_Nhan-Thu.tfp       file dự án
    Selects/                      Decor, Backdrop, Ceremony, Party
    Export/
        Facebook-Post-1080x1350/
        Album-25x35-cm/
    Previous/                     các lần xuất trước, và file dự án trước khi cập nhật app
```

- Tên thư mục và file luôn không dấu, ngày theo dạng năm-tháng-ngày để tự xếp đúng thứ tự.
- App tự lưu sau mỗi thao tác. **Save** (⌘S) đặt tên cho một phiên bản để quay lại sau.
- Dự án của bản trước (`.ghp`, `.ghepanh`) mở ra sẽ được đổi sang `.tfp`.
- Muốn lên Google Drive: cài Google Drive cho máy tính rồi chọn một thư mục trong Drive ở mục Location.
- Mỗi lần xuất có `report.txt`: ảnh nào ở đâu, ảnh nào bị loại và vì sao, chỗ nào cần kiểm tra (tìm chữ `CHECK`).

## Dung lượng

App không lưu bản sao ảnh. Ảnh xem trước nằm trong bộ nhớ (tối đa 300 MB) và mất khi thoát. Thư mục `~/.twofold` chỉ có cài đặt, danh sách dự án và số liệu phân tích. File `.tfp` có một ảnh bìa nhỏ khoảng 20 đến 40 KB để nhận ra dự án.

## Chạy bằng Terminal (tùy chọn)

Giải nén `twofold.zip`, gõ `bash ` (có dấu cách), kéo file `cai_dat.sh` vào Terminal, bấm Return, rồi mở cửa sổ Terminal mới.

```
twofold social ~/Pictures/EventA --nen-tang instagram --so-anh 30
twofold social ~/Pictures/EventA --nen-tang tiktok --carousel --so-anh 15
twofold album ~/Pictures/EventA --kho 25x35 --so-anh 55 --luu-vao ~/Desktop/EventA
```

## Cách chọn ảnh: thang 0 đến 5 sao

App xếp hạng riêng từng bộ sưu tập, nên bộ ít ảnh không bị mất hết. 

| Mức | Trong số ảnh không lỗi |
|---|---|
| ★★★★★ | 5% đẹp nhất |
| ★★★★ | 10% |
| ★★★ | 20% |
| ★★ | 30% |
| ★ | 35%, phần còn lại |
| 0 sao | chỉ ảnh trùng trong một loạt bấm và ảnh mờ, nhòe rõ |

Ảnh mờ là ảnh có độ nét chưa bằng một phần tư mức giữa của cả buổi. Ảnh nhòe nhẹ không bị 0 sao, chỉ bị xếp ít sao hơn. Phần nào của buổi tiệc cũng có ảnh ở mức cao. Bộ sưu tập ít ảnh thì có tối thiểu 1 tấm 5 sao, 2 tấm từ 4 sao và 3 tấm từ 3 sao.

Cần bao nhiêu ảnh thì lấy từ 5 sao xuống. Bộ sưu tập nào cũng được ít nhất 3 ảnh nếu có. Ảnh 0 sao vẫn bấm để lấy lại được.

Điểm của ảnh gồm độ nét trên khuôn mặt 40%, thẩm mỹ 35%, chất lượng khuôn mặt 25%. Ảnh đủ nét là gần như trọn phần điểm độ nét, nét hơn nữa không được cộng thêm bao nhiêu. Ảnh nhắm mắt chỉ bị trừ điểm, không bị loại thẳng, vì app hay nhầm người cúi mặt hoặc cười híp mắt.

Khi ghép, app tránh để chung một bố cục những ảnh khác không gian, chụp cách xa nhau, chênh sáng tối nhiều, hoặc trộn đen trắng với màu. Người trong ảnh được ưu tiên nhìn vào trong trang. Ảnh không có mặt người được cắt quanh vùng gây chú ý do Apple Vision tìm.

Điểm thẩm mỹ và chất lượng khuôn mặt lấy từ Apple Vision. Thẩm mỹ cần macOS 15 trở lên; máy cũ hơn thì app bỏ phần đó và vẫn chạy.
Nếu chụp bằng nhiều máy, hãy chỉnh đồng hồ các máy khớp nhau, vì thứ tự ảnh dựa vào giờ chụp.

## Nhiều ảnh, nhiều máy

Chọn thư mục mẹ là đủ, app đọc cả thư mục con (ví dụ `Máy A`, `Máy B`).

- Trùng tên nhưng khác ảnh: giữ cả hai, hiện thành `Máy A/DSC0001.jpg` và `Máy B/DSC0001.jpg`.
- Cùng một file chép hai nơi: chỉ dùng một bản, bản kia ghi trong báo cáo.

App không đổi tên, không di chuyển và không xóa ảnh gốc.

## Chấm điểm bằng AI (không bắt buộc)

Mặc định app chấm ảnh bằng **Apple Vision** có sẵn trong macOS, không cần cài đặt hay kết nối mạng. Muốn chấm thêm bằng AI khác thì mở **Preferences**, chọn ở mục **Photo Rating**: Gemini, ChatGPT, Claude, Grok, OpenRouter, hoặc **Local Server (localhost)**. Lưu key xong app tự kiểm tra kết nối và chọn sẵn một model gọn nhẹ.

- **Local Server (localhost)** là LM Studio hoặc Ollama do bạn tự mở trên máy, với một model đọc được ảnh. Đây không phải Apple Vision. Miễn phí, ảnh không rời khỏi máy.
- Các hãng còn lại nhận bản thu nhỏ của ảnh và tính tiền theo lượt dùng API, tách khỏi gói chat hằng tháng. Với ảnh khách hàng, xem điều khoản dữ liệu của hãng trước.
- Mỗi AI chấm một kiểu, nên dùng một hãng cho cả buổi tiệc.

## Trước khi in

Mặc định: JPG trang đôi, 300 DPI, sRGB, bleed 5 mm, lề 15 mm. Hỏi xưởng ba điều rồi sửa ở bước Layout nếu khác:

1. Bleed bao nhiêu mm, hay xưởng tự thêm (khi đó đặt bleed là 0)?
2. Nộp file trang đôi hay từng trang rời? Kiểu từng trang rời không có bleed ở phía gáy.
3. Có bắt buộc CMYK không? Nếu có, xin file ICC của xưởng rồi chọn ở mục Color Space. Không có ICC thì cứ để sRGB.

Khổ tự nhập là khổ **một trang**, không phải khổ khi mở ra. Tỉ lệ rộng/cao cho phép từ 0,6 đến 1,7.

## Cập nhật

Mỗi lần mở, app hỏi GitHub số phiên bản mới nhất và hiện thông báo khi có bản mới. Không có mạng thì app vẫn mở bình thường. App chỉ tải và cài khi bạn bấm **Update**. Cũng có thể mở **Preferences**, bấm **Check for Updates**. Trong **More Options** có **Install from File…** (file `twofold.zip`, dùng khi không có mạng) và **Restore Previous Version**.

Lần đầu bản mới mở một dự án của bản cũ, app chép file cũ vào `Previous/<giờ>_before-update/` rồi mới ghi. Muốn dùng lại app bản cũ thì mở file trong đó, vì bản cũ không mở được dự án đã chuyển sang bản mới.

App kiểm từng file trong gói trước khi cài. Cài xong thì thoát (⌘Q) rồi mở lại. Phiên bản không mở được thì app tự về bản trước. Phiên bản nào đổi cả thư viện đi kèm thì app báo cài lại bằng `.dmg`.

## Góp ý

Bấm hình bong bóng thoại ở góc trên, viết mô tả, rồi bấm **Capture Twofold Window** để chụp cửa sổ app hoặc **Attach Image…** để gắn ảnh có sẵn (tối đa 5 ảnh). Có thể kèm số liệu về gu chọn ảnh, không có ảnh hay tên file. App gom tất cả vào thư mục `Feedback` cạnh các dự án và **không tự gửi**; bạn xem lại rồi tự gửi qua email.

Ảnh chụp sẽ thấy cả ảnh đang mở, nên hãy dùng bộ ảnh bạn được phép chia sẻ.

## Gỡ

Xóa Twofold trong Applications và thư mục `~/.twofold`. Dự án của bạn nằm ở nơi lưu đã chọn, không bị xóa. Nếu có cài lệnh Terminal thì xóa thêm `~/.local/bin/twofold` và hai dòng "them boi twofold" cuối file `~/.zshrc`.
