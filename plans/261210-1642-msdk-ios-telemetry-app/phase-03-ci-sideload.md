---
phase: 3
title: "CI GitHub Actions + quy trình sideload miễn phí"
status: pending
priority: P1
effort: "0.5-1 ngày"
dependencies: [1, 2]
---

# Phase 03: CI build + sideload

## Overview

Workflow GitHub Actions trên macOS runner (miễn phí, repo public): `xcodegen` + `pod install` +
`xcodebuild` → artifact **IPA unsigned** (không ký, không cần cert trên CI). User tải IPA về
laptop Windows → ký + cài bằng **Sideloadly/3uTools + Apple ID free** qua cáp Lightning.

## Context Links

- [plan.md](plan.md) — quyết định build $0
- [phase-02-ios-app-mvp.md](phase-02-ios-app-mvp.md) — project.yml/Podfile/scheme
- GitHub Actions: public repo = macOS runner miễn phí (đã tra 12/10/2026); private mới tính
  tiền theo phút ×10 — không liên quan vì đã chốt public.

## Key Insights

- CI **không ký** app (không có cert/Apple ID trên CI) → `xcodebuild -sdk iphoneos
  CODE_SIGNING_ALLOWED=NO CODE_SIGN_IDENTITY=""` → export IPA thô; việc ký về Sideloadly trên
  Windows. Đây là điểm mấu chốt giúp flow miễn phí chạy được.
- `Info.plist` cần App Key: CI lấy từ **GitHub Secret** (` secrets.DJI_APP_KEY`) → sed/thay thế
  vào `Info.plist` trước khi build. File `Info.plist` thật bị gitignore.
- Zip `DJI-SDK-iOS` (~hàng trăm MB, tải từ CDN DJI) → cache để build sau nhanh
  (`actions/cache` cho `~/Library/Caches/CocoaPods` + pod repo).
- Framework build 2022 có thể đòi Xcode cũ hơn bản mới nhất trên runner → nếu build lỗi, thử
  pinned `macos-13` (Intel/Xcode 14-15) hoặc `macos-14`/`macos-15` lần lượt; ghi lại bản xanh
  vào workflow. (Rủi ro đã biết, mitigation = thử lần lượt, không đoán.)
- Sideloadly: free, chạy Windows, cần Apple ID (user tự nhập vào tool, không đi qua code/CI);
  chứng chỉ free **7 ngày** → mỗi tuần mở app 1 lần khi iPhone cùng Wi-Fi với AltServer, hoặc
  sideload lại (~5 phút). Nhắc lại ký trước tuần demo (phase-04).
- iPhone 7 Plus cắm Windows: cần iTunes/Apple Devices app trên Windows để nhận device (driver
  Apple) — bước chuẩn bị cho user.

## Requirements

- Functional:
  - Push lên `main` → workflow chạy tự động → artifact IPA tải được (nét chữ: `HereticUav-*.ipa`
    hoặc tương đương theo scheme).
  - App Key từ secret, không xuất hiện trong log CI (mask) và không trong repo.
  - Workflow có bước chạy unit-test thuần (nếu có logic kiểm được trên simulator x86_64 —
    lưu ý pod DJI chỉ hỗ trợ simulator x86_64, không có Apple Silicon simulator).
- Non-functional: build xanh < 20 phút (có cache); secret không lộ; repo public không chứa
  Info.plist thật.

## Implementation Steps

1. Viết `.github/workflows/build-ios-ipa.yml`: checkout → cài XcodeGen (`mint`/`brew install
   xcodegen`) → `xcodegen generate` → copy Info.plist từ template + thay `__DJI_APP_KEY__` bằng
   secret → `pod install` (cache) → `xcodebuild ... CODE_SIGNING_ALLOWED=NO` → `xcrun
   ipa`/đóng IPA thô bằng `Payload/` folder + zip → `upload-artifact`.
2. Chạy build đầu tiên, đọc log, sửa theo lỗi thực tế (Xcode version, EXCLUDED_ARCHS, bitcode
   warning...).
3. User cài Sideloadly (hoặc 3uTools) + Apple Devices app trên Windows; sideload IPA lần đầu;
   tin cậy Apple ID trong Cài đặt → General → VPN & Device Management trên iPhone.
4. Viết `msdk-ios-app/README.md` mục "Sideload & ký lại hàng tuần" từng bước chụp theo UI
   Windows (text).
5. (User) Thử gửi thử UDP tới laptop khi chưa bay: app connect SDK không cần bay — nhưng cần
   RC bật + aircraft bật; test đầu có thể làm trong nhà.

## Todo List

- [ ] build-ios-ipa.yml (xcodegen + pod cache + unsigned build + artifact)
- [ ] Build CI xanh lần đầu (ghi lại image/Xcode chạy được)
- [ ] Secret DJI_APP_KEY vào repo GitHub (user thao tác web)
- [ ] User: cài Apple Devices + Sideloadly trên Windows, sideload lần đầu
- [ ] README: hướng dẫn ký lại 7 ngày

## Success Criteria

- [ ] Push code → CI tự build → tải IPA về được
- [ ] IPA cài lên iPhone 7 Plus chạy được, connect được Mini 2 (RC + aircraft bật)
- [ ] App Key không lộ trong log/repo (kiểm tra `grep` repo + xem log CI)
- [ ] Quy trình sideload lại sau 7 ngày thực hiện được bởi user không cần Claude

## Risk Assessment

- Xcode mới không build được pod 2022 → pinned runner image; worst case hỏi cộng đồng DJI
  forum (4.16.2 + Xcode version nào đã có người build — tra tiếp khi gặp lỗi).
- Free Apple ID đôi khi lỗi provisioning (throttle tạo cert) → sideload lại lần 2 thường được;
  giữ IPA artifact 30 ngày để ký lại nhanh.
- GitHub có thể thay đổi chính sách free macOS → rủi ro thấp (repo public là case được ưu tiên);
  phương án dự phòng nếu CI chết: mượn Mac lab (phương án B đã bàn).

## Next Steps

Phase-04 test end-to-end sau khi IPA chạy được trên iPhone thật.