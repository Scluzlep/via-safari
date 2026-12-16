# Via Safari

将 Via 国内版（`mark.via`）的桌面名称改为 **Safari**、使用 iOS 26 Safari 图标，并将检查更新入口指向本项目：旧版使用公开 JSON；Via 7.6.2（20261214）起发现应用市场式更新入口时，改为打开本项目的最新 Release 页面，手动下载 APK。非官方修改版，与 Via、Apple 无关。

## 自动更新

- 每 6 小时（北京时间 02:27、08:27、14:27、20:27）检查一次 [Via 官方 JSON](https://res.viayoo.com/v1/latest_cn.json)。
- 若对应的 GitHub Release 已存在，则跳过 APK 构建。只有上游有新版本时才下载 APK、反编译、重新打包、签名、发布。\n- 公开仓库定时任务可能在 60 天无活动后停止；已加入约 45 天一次的轻量保活提交，不额外触发 Action。
- 获取 APK：[Via 官网下载地址](https://res.viayoo.com/v1/via-release-cn.apk)
- 本地更新 JSON：[latest_cn.json](https://raw.githubusercontent.com/Scluzlep/via-safari/main/latest_cn.json)（首次成功发布后生成）。
- 下载修改版：[Releases](../../releases)
- 手动触发：[Actions](../../actions/workflows/via-safari.yml) → Run workflow。

旧版按原生更新 URL 定位；新版按关于页面、应用市场调用及同类 URL 打开方法定位，不依赖混淆类名。新版 Release 页面模式不是应用内自动检测版本。若匹配不唯一或结构未知则拒绝发布。

## 必须配置的签名 Secrets

首次运行前需要在 [Actions secrets](../../settings/secrets/actions) 设置两个仓库密钥。生成的 keystore 不要提交到 Git：

```bash
# 需要 Java JDK、GitHub CLI (gh)，先登录：gh auth login
export SIGNING_PASSWORD='换成你自己的强密码'
keytool -genkeypair -keystore safari.p12 -storetype PKCS12 \
  -alias safari -keyalg RSA -keysize 3072 -validity 36500 \
  -storepass "$SIGNING_PASSWORD" -keypass "$SIGNING_PASSWORD" \
  -dname "CN=Via Safari Mod"
base64 -w0 safari.p12 | gh secret set SIGNING_KEYSTORE_BASE64 -R Scluzlep/via-safari
printf '%s' "$SIGNING_PASSWORD" | gh secret set SIGNING_PASSWORD -R Scluzlep/via-safari
unset SIGNING_PASSWORD
```

macOS 的 `base64` 若不支持 `-w0`，可改用 `base64 < safari.p12 | tr -d '\n'`。请离线备份 `safari.p12` 和密码，所有后续更新必须用同一把私钥签名。核心破解可能允许覆盖签名不同的 APK，但是否成功取决于设备，不应据此每次更换签名。

## 设计

通过 Apktool 3.0.3 修改 Launcher 相关的 Manifest 图标与名称、更新配置地址及 APK versionCode。构建后采用 `zipalign` 和 `apksigner` 验证。Release 先发布，成功后才更新公开的 `latest_cn.json`（APK 链接及 MD5 都指向魔改版）。

构建时优先使用 [The Apple Wiki](https://theapplewiki.com/images/applewiki/b/b0/Safari_26_icon.png) 提供的 1024×1024 Safari 26 图标；若下载失败则回落至仓库已包含的图标。\n\n图标文件 `assets/safari26.png` 来自 [kkkik/iOS26](https://github.com/kkkik/iOS26) 的 `com.apple.mobilesafari-large.png` 提取版。相关商标及图标归原权利人所有。请备份原 Via 浏览器的数据再进行覆盖安装。
