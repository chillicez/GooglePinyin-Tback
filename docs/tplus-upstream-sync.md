# 上游主线同步指南

本仓库将 T+ 双字母布局与拼音笔画过滤补丁拆分到了独立模块中，下次上游 `huaxianyan/ComebackGooglePinyinInput` 有大更新时，只需按以下步骤快速同步。

## 一、拉取并合并上游主线

```powershell
git fetch upstream
git rebase upstream/master
# 如果不想改写本地提交历史，也可以改用普通合并：
# git merge upstream/master
```

- 新增的 50 余个 T+ 独立文件（`scripts/tplus_patches.py`、`patches/res/xml/*tplus*`、`StrokeFilter*.java/.smali`、`third_party/conway-stroke-data/`、`verify_tplus.py`、`verify_stroke_filter.py` 等）不会与上游发生冲突。
- 仅以下少量下游接触点文件在合并时可能出现冲突：
  - `version.properties`：采用上游新版本号与 `TARGET_SDK`，但保持 `SIGNING_MODE=legacy` 与 `TPLUS_VERSION`（发布 Tag 规范为 `v<VERSION_NAME>_tplus<TPLUS_VERSION>`）
  - `scripts/apply_patches.py`：仅保留 2 处极小改动（`FORMAL_APPLICATION_ID` 改 `.tplus` 包名，以及末尾调用 `apply_tplus_patches(decoded)`）
  - `scripts/build_modern_settings_host.py`、`scripts/prepare_compose_host_manifest.py`：仅 1 行 `.tplus` 包名常量
  - `.github/workflows/build-release.yml`：保留 `.tplus` 包名、`SIGNING_MODE` 允许 `legacy` 以及 T+ 校验步骤
  - `modern-settings/` 内的 `BooleanSettingContracts.kt`、`InputSettingsScreens.kt`、`LegacySettingsRepository.kt`、`BooleanSettingContractsTest.kt` 与 4 个 `strings.xml`：仅保留 `tplusStrokeFilter` 相关几行
  - `scripts/verify_modern_settings_runtime.py`、`scripts/verify_simplified_traditional_header_toggle.py`、`scripts/verify_chinese_copywriting.py`、`patches/res/layout/keyboard_candidates_header_inner*.xml` 与 `README.md`

## 二、运行一键同步校验

解决完冲突后，执行一条命令即可校验全部本地不变量与静态门禁：

```powershell
python scripts/verify_tplus_sync.py --check-upstream-diff <上次同步提交>..upstream/master
```

该脚本会自动完成以下检查：

1. 校验 `.tplus` 包名在全部 5 处配置中保持一致，且 `version.properties` 仍为 `SIGNING_MODE=legacy`。
2. 校验 `apply_patches.py` 与 `tplus_patches.py` 的挂载关系和语法正确性。
3. 执行全部 11 项静态门禁与简繁切换源码检查。
4. 扫描上游本次新增提交是否引入了按 `keyboard_zh_cn_pinyin_` 或 `processors_zh_cn_pinyin_` 枚举的新功能，提醒是否需要同步接入 T+ 键盘。

## 三、推送并由 GitHub Actions 验收最终 APK

```powershell
git push origin master
```

推送后，GitHub Actions 会自动使用仓库中已配置好的个人签名密钥完成编译，并对解包后的最终 APK 执行 `verify_tplus.py`、`verify_stroke_filter.py` 及全部上游门禁。如果上游改动影响了任何 Smali 锚点，Actions 会在构建阶段直接定位到具体文件和行。
