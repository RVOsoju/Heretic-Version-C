---
phase: 1
title: "Repo public + DJI App Key"
status: completed
priority: P1
effort: "1h (việc tay user)"
dependencies: []
---

# Phase 01: Repo public + DJI App Key

## Overview

Tạo hạ tầng tài khoản để app có chỗ build (GitHub public repo) và chỗ đăng ký với DJI (App Key).
Toàn bộ là việc tay của user — Claude không làm thay được (cần tài khoản/2FA của user).

## Context Links

- [plan.md](plan.md) — quyết định + phạm vi
- Kho nhớ: `project-heretic-uav-choice` — podspec đã verify (min iOS 9.0, arm64 device)

## Key Insights

- **Repo chính `RVOsoju/Heretic-Version-C` TUYỆT ĐỐI không đổi sang public** (chứa report,
  checkpoint, toàn bộ code HUD). App nằm ở repo **mới, public, riêng**.
- `gh` CLI trên server **chưa auth** (`gh auth status` → not logged in) → cần `gh auth login`
  hoặc user thao tác trên web GitHub.
- DJI App Key **miễn phí**, đăng ký tại developer.dji.com; App Key ràng với **bundle ID**
  → bundle ID phải chốt trước, ghi vào `project.yml` của app (phase-02) và trùng khít khi ký
  Sideloadly (phase-03).
- App Key **không được commit** vào repo (kể cả repo public) — phase-03 nhét vào GitHub Secret
  rồi workflow nhúng vào Info.plist lúc build.

## Requirements

- Functional:
  - Repo public mới tồn tại, tên gợi ý `heretic-uav-msdk-ios` (user có thể đổi).
  - Bundle ID chốt (gợi ý: `com.rvosju.hereticuav` — user đặt lại cũng được, miễn thống nhất
    3 chỗ: project.yml, DJI Developer, Sideloadly).
  - DJI App Key tạo xong cho bundle ID đó, nằm sẵn trong ghi chú của user.
- Non-functional: không lộ App Key trong bất kỳ file nào của repo; không đụng repo chính.

## Implementation Steps

1. (User) Tạo repo public mới trên github.com/RVOsoju (web) — KHÔNG tick "add README" để khỏi
   xung đột khi push từ server.
2. (User) `gh auth login` trên server (hoặc cấp cách push: SSH key / PAT — PAT để user tự quản,
   không đưa vào file repo).
3. (User) Đăng ký/đăng nhập developer.dji.com → MyApp → tạo App Key: dán bundle ID → nhận key.
4. (Claude) Thêm `msdk-ios-app/` vào `.gitignore` của repo chính (nested repo, không track ở
   repo chính).
5. (Claude) `git init` tại `msdk-ios-app/`, remote trỏ repo public mới.

## Todo List

- [x] User: tạo repo public mới (14/12: `RVOsoju/heretic-uav-msdk-ios`, empty, không README)
- [x] User: gh auth login / phương thức push (14/12: gh 2.4.0 web device flow ✓ RVOsoju + `gh auth setup-git`; scope `workflow` ✓ sau refresh)
- [x] User: chốt bundle ID + tạo DJI App Key (14/12: App Key ✓ từ developer.dji.com → GitHub Secret `DJI_APP_KEY` ✓ repo heretic-uav-msdk-ios; key không nằm trong file nào ✓; bundle `com.rvosju.hereticuav` user xác nhận khớp DJI Developer = project.yml ✓)
- [x] Claude: gitignore nested repo + git init app (gitignore: commit dc1fa56b; init + commit 7533400 + remote origin ✓; push origin/main ✓ 14/12)

## Success Criteria

- [x] Repo public tồn tại, remote push được từ server (14/12: push 7533400 → origin/main ✓)
- [x] Bundle ID + App Key thống nhất, App Key chưa xuất hiện trong code (14/12: bundle `com.rvosju.hereticuav` = DJI Developer = project.yml = Sideloadly; grep key trong repo → 0 hit, key chỉ sống trong secret + Info.plist sinh lúc CI)
- [x] `git status` repo chính sạch (msdk-ios-app/ ignored) (14/12: `git check-ignore msdk-ios-app` ✓ không hiện trong status; M/?? còn lại = thay đổi W8 chờ user commit)

## Risk Assessment

- Repo public lộ mã nguồn app → chấp nhận (đã chốt); App Key/HUD code không nằm trong app repo.
- User chưa có tài khoản DJI Developer → đăng ký free, cần email xác thực.

## Next Steps

Phase-02 có thể bắt đầu song song (code Swift không chờ App Key — chỉ cần bundle ID để ghi
vào project.yml).