# 诗境 — Android APK 打包指南

## 前提

- 项目已部署到云端，有公网 URL（如 `https://shijing.railway.app`）
- 电脑已安装 Node.js

## 一键打包

```bash
# 1. 安装 Capacitor CLI
npm install -g @capacitor/cli @capacitor/core @capacitor/android

# 2. 创建 Android 壳工程
cd C:\Users\Cr\Desktop\aigc大赛
mkdir android-app && cd android-app
npx @capacitor/cli init 诗境 com.shijing.app --web-dir=../static

# 3. 配置为 WebView 指向公网地址
npx cap add android

# 4. 编辑 android/app/src/main/java/.../MainActivity.java
#    修改 onCreate 中的 URL 为你的公网地址

# 5. 构建 APK
npx cap open android    # 打开 Android Studio
# 在 Android Studio 中: Build → Build Bundle(s) / APK(s) → Build APK(s)

# 6. APK 输出位置
# android/app/build/outputs/apk/debug/app-debug.apk
```

## 或使用在线打包（更简单）

1. 打开 https://www.pwabuilder.com
2. 输入你的公网 URL
3. 点击「Android」→「Download」
4. 得到 APK 文件，传手机安装

## APK 体验

| 特性 | 说明 |
|---|---|
| 全屏运行 | 无浏览器底栏/地址栏 |
| 桌面图标 | 和普通 App 一样 |
| 离线打开 | Service Worker 缓存基础页面 |
| 推送通知 | 此版本不支持 |
| 更新 | 云端更新，无需重装 APK |
