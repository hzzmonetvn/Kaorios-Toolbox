# Kaorios Toolbox — Manual Patch Guide (2.0.6.4+)

Complete **Core** below to get Play Integrity Fix, Keybox, and Strong attestation working. Everything in **Optional Features** can be skipped if you don't need it.

## Setup

1. Grab `classes.dex` and `libkaoripif.so` from the Patcher APK (`assets/kaorios-payload/`) or run `kaorios-patcher extract-payload --out payload`.
2. Decompile `framework.jar` and `services.jar` with `baksmali` (or MT Manager).
3. Copy Kaorios `classes.dex` into `framework.jar` as the last DEX file (e.g. if the ROM ends at `classes5.dex`, name it `classes6.dex`).

> **Quick register rule:** When you need a free temp register `vX`, bump `.registers N` to `N+1` and use `vX = v(N - param_count)`. If any register exceeds `v15`, switch `invoke-static {r}` to `invoke-static/range {r .. r}`.

---

## Part 1 — Core (`framework.jar`)

### 1) `ActivityThread`
**Class:** `Landroid/app/ActivityThread;`
**Method:** `handleBindApplication(Landroid/app/ActivityThread$AppBindData;)V`

Find the `mBoundApplication` assignment:
```smali
iput-object vA, vB, Landroid/app/ActivityThread;->mBoundApplication:Landroid/app/ActivityThread$AppBindData;
```
Add directly **below** (`vA` holds `AppBindData`):
```smali
invoke-static {vA}, Landroid/security/kaorios/KaoriosHook;->initActivityThread(Ljava/lang/Object;)V
```

---

### 2) `Instrumentation`
**Class:** `Landroid/app/Instrumentation;`

**Method A:** `newApplication(Ljava/lang/Class;Landroid/content/Context;)Landroid/app/Application;`
Add directly **before** `return-object vR`:
```smali
invoke-static {p1}, Landroid/security/kaorios/KaoriosHook;->initContext(Landroid/content/Context;)V
```
*(Note: if a ROM mod like `SRUtilsProxy` overwrites `p1` with a `String` mid-method, save `move-object/from16 vX, p1` at method entry and pass `vX` instead of `p1` to avoid a bootloop.)*

**Method B:** `newApplication(Ljava/lang/ClassLoader;Ljava/lang/String;Landroid/content/Context;)Landroid/app/Application;`
Add directly **before** `return-object vR`:
```smali
invoke-static {p3}, Landroid/security/kaorios/KaoriosHook;->initContext(Landroid/content/Context;)V
```

---

### 3) `ApplicationPackageManager`
**Class:** `Landroid/app/ApplicationPackageManager;`
**Method:** `hasSystemFeature(Ljava/lang/String;I)Z`

Add right **below** `.registers X` (or after `.end param` / `.end annotation`):
```smali
invoke-static {p1, p2}, Landroid/security/kaorios/KaoriosHook;->hasSystemFeature(Ljava/lang/String;I)Ljava/lang/Boolean;
move-result-object v0

if-eqz v0, :cond_kaorios
invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z
move-result v0
return v0

:cond_kaorios
```

---

### 4) `AndroidKeyStoreKeyPairGeneratorSpi`
**Class:** `Landroid/security/keystore2/AndroidKeyStoreKeyPairGeneratorSpi;`
**Method:** `generateKeyPair()Ljava/security/KeyPair;`

Bump `.registers` by `+1` (e.g. `15 -> 16`, then `vX = v14`), and add right **below** `.registers`:
```smali
invoke-static {p0}, Landroid/security/kaorios/KaoriosHook;->initGenerateSoftwareKeyPair(Ljava/lang/Object;)Ljava/security/KeyPair;
move-result-object vX

if-eqz vX, :cond_kaorios
return-object vX

:cond_kaorios
```

---

### 5) `AndroidKeyStoreSpi`
**Class:** `Landroid/security/keystore2/AndroidKeyStoreSpi;`
**Method:** `engineGetCertificateChain(Ljava/lang/String;)[Ljava/security/cert/Certificate;`

Find the tail block before `return-object vC`:
```smali
const/4 vA, 0x0
aput-object vB, vC, vA
```
Add right **below** (`vC` is the returned certificate array register):
```smali
invoke-static {p0, p1, vC}, Landroid/security/kaorios/KaoriosHook;->CertificateChainIfNeeded(Ljava/lang/Object;Ljava/lang/String;[Ljava/security/cert/Certificate;)[Ljava/security/cert/Certificate;
move-result-object vC
```
*(2.0.6+ uses the 3-argument overload `{p0, p1, vC}`, unlike legacy 2.0.3.)*

---

### 6) `KeyStoreSecurityLevel` *(required for KeyMint / Strong / Leaf mode)*
**Class:** `Landroid/security/KeyStoreSecurityLevel;`

**a. Add field** under `# instance fields`:
```smali
.field private mSecurityLevelInt:I
```

**b. In `<init>(Landroid/system/keystore2/IKeystoreSecurityLevel;)V`**, add before `return-void`:
```smali
const/4 v0, 0x1
iput v0, p0, Landroid/security/KeyStoreSecurityLevel;->mSecurityLevelInt:I
```

**c. Add setter method** at the end of the class:
```smali
.method public setSecurityLevelInt(I)V
    .registers 2
    iput p1, p0, Landroid/security/KeyStoreSecurityLevel;->mSecurityLevelInt:I
    return-void
.end method
```

**d. In `generateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[B)Landroid/system/keystore2/KeyMetadata;`**

- Add **at method entry** (bump `.locals` by `+7` for consecutive registers `vA..vG`):
```smali
move-object/16 vA, p0
move-object/16 vB, p1
move-object/16 vC, p2
move-object/16 vD, p3
move/16 vE, p4
move-object/16 vF, p5
iget vG, p0, Landroid/security/KeyStoreSecurityLevel;->mSecurityLevelInt:I
invoke-static/range {vA .. vG}, Landroid/security/kaorios/KaoriosHook;->maybeGenerateKey(Landroid/security/KeyStoreSecurityLevel;Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[BI)Landroid/system/keystore2/KeyMetadata;
move-result-object vA
if-eqz vA, :cond_kaorios
return-object vA

:cond_kaorios
```
- Add **before `return-object vR`**:
```smali
invoke-static {p1, vR}, Landroid/security/kaorios/KaoriosHook;->postGenerateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyMetadata;)Landroid/system/keystore2/KeyMetadata;
move-result-object vR
```

---

### 7) `KeyStore2` *(required for KeyMint / Strong / Leaf mode)*
**Class:** `Landroid/security/KeyStore2;`

**a. Method:** `getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;`
- At entry (bump `.registers` by `+1` for `vX`):
```smali
invoke-static {p1}, Landroid/security/kaorios/KaoriosHook;->preGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;
move-result-object vX
if-eqz vX, :cond_kaorios
return-object vX

:cond_kaorios
```
- Before `return-object vR`:
```smali
invoke-static {p1, vR}, Landroid/security/kaorios/KaoriosHook;->postGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;
move-result-object vR
```

**b. Method:** `deleteKey(Landroid/system/keystore2/KeyDescriptor;)V` — add at entry:
```smali
invoke-static {p1}, Landroid/security/kaorios/KaoriosHook;->deleteKeyIfVirtual(Landroid/system/keystore2/KeyDescriptor;)Z
move-result v0
if-eqz v0, :cond_kaorios
return-void

:cond_kaorios
```

**c. Method:** `lambda$getSecurityLevel(I...)Landroid/security/KeyStoreSecurityLevel;` *(or `getSecurityLevel(I)`)*.
Before `return-object vR` (`pS` is the `int securityLevel` param — `p0` in a static lambda, `p1` in an instance method):
```smali
if-eqz vR, :cond_kaorios_ksl
invoke-virtual {vR, pS}, Landroid/security/KeyStoreSecurityLevel;->setSecurityLevelInt(I)V

:cond_kaorios_ksl
```

---

## Part 2 — Core (`services.jar`)

### 1) `SystemServer`
**Class:** `Lcom/android/server/SystemServer;`
**Method:** `run()V`

Find:
```smali
invoke-static {}, Landroid/os/Looper;->loop()V
```
Add directly **above**:
```smali
invoke-static {}, Landroid/security/kaorios/KaoriosHook;->initSystemServer()V
```

---

## Part 3 — Optional Features (skip what you don't need)

### A. Hide App List / HMA (`services.jar`)
1. `Lcom/android/server/pm/ComputerEngine;` → `shouldFilterApplication(...)Z` (3-param or 7-param overload) — add at entry (`pUser` = `p3` for 3-param, `p5` for 7-param):
```smali
if-eqz p1, :cond_kaorios
invoke-interface {p1}, Lcom/android/server/pm/pkg/PackageStateInternal;->getPackageName()Ljava/lang/String;
move-result-object vX
if-eqz vX, :cond_kaorios
invoke-static {p2, vX, pUser}, Landroid/security/kaorios/KaoriosHook;->shouldHideAppListForCaller(ILjava/lang/String;I)Z
move-result vX
if-eqz vX, :cond_kaorios
const/4 vX, 0x1
return vX

:cond_kaorios
```
2. `Lcom/android/server/pm/ComputerEngine;` → `getPackageStates()Landroid/util/ArrayMap;` — before `return-object vR`:
```smali
invoke-static {vR}, Landroid/security/kaorios/KaoriosHook;->maybeFilterPackageStateMapForCallingUid(Landroid/util/ArrayMap;)Landroid/util/ArrayMap;
move-result-object vR
```
3. `Lcom/android/server/pm/AppsFilterBase;` → `shouldFilterApplication(...PackageStateInternal;I)Z` — add at entry (`p2` = `callingUid`, `p4` = `PackageStateInternal`):
```smali
if-eqz p4, :cond_kaorios
invoke-interface {p4}, Lcom/android/server/pm/pkg/PackageStateInternal;->getPackageName()Ljava/lang/String;
move-result-object vA
if-eqz vA, :cond_kaorios
invoke-interface {p4}, Lcom/android/server/pm/pkg/PackageStateInternal;->isSystem()Z
move-result vB
invoke-static {p2, vA, vB}, Landroid/security/kaorios/KaoriosHook;->shouldHidePackageForUid(ILjava/lang/String;Z)Z
move-result vA
if-eqz vA, :cond_kaorios
const/4 vA, 0x1
return vA

:cond_kaorios
```

### B. Hide Developer Options & Accessibility
1. `framework.jar` → `Landroid/provider/Settings$NameValueCache;` → `getStringForUser(Landroid/content/ContentResolver;Ljava/lang/String;I)Ljava/lang/String;` — add at entry:
```smali
invoke-static/range {p1 .. p3}, Landroid/security/kaorios/KaoriosHook;->shouldHideDevStatusFromNameValueCache(Landroid/content/ContentResolver;Ljava/lang/String;I)Ljava/lang/String;
move-result-object v0
if-eqz v0, :cond_kaorios
return-object v0

:cond_kaorios
```
2. `framework.jar` → `Landroid/content/ContentProvider$Transport;`:
   - `call(...)Landroid/os/Bundle;`: before each `return-object vR`, call `KaoriosHook;->maybeSpoofSettingsCall(p1, p2, p3, p4, vR)` → `move-result-object vR`.
   - `query(...)Landroid/database/Cursor;`: before each `return-object vR`, call `KaoriosHook;->maybeSpoofSettingsQuery(p1, p2, vR)` → `move-result-object vR`.
3. `services.jar` → `Lcom/android/server/accessibility/AccessibilityManagerService;`:
   - `addClient(...)J`: before `return-wide vR`, call `Binder;->getCallingUid()I` → `KaoriosHook;->maybeSpoofAccessibilityState(IJ)J` → `move-result-wide vR` (keep outside any `.catchall` / `monitor-exit` region).
   - `getEnabledAccessibilityServiceList(II)Ljava/util/List;` & `getInstalledAccessibilityServiceList(I)...`: at entry, call `Binder;->getCallingUid()I` → `KaoriosHook;->shouldHideAccessibilityForUid(I)Z`; if `true`, return `Collections;->emptyList()` (or `ParceledListSlice;->emptyList()`).

### C. Spoof Installer Source
- `framework.jar` → `Landroid/app/ApplicationPackageManager;`:
  - `getInstallerPackageName(Ljava/lang/String;)Ljava/lang/String;`: before `return-object vR`, wrap with `KaoriosHook;->maybeSpoofInstallerPackageName(p1, vR)`.
  - `getInstallSourceInfo(Ljava/lang/String;)Landroid/content/pm/InstallSourceInfo;`: before `return-object vR`, wrap with `KaoriosHook;->maybeSpoofInstallSourceInfo(p0, p1, vR)`.
- `services.jar` → `Lcom/android/server/pm/ComputerEngine;`:
  - In `getInstallerPackageName` and `getInstallSourceInfo`, wrap the installer package string with `KaoriosHook;->filterInstallerPackageName(null, callingUid, userId, targetPkg, installerPkg)`.

### D. Disable Secure Flag (`services.jar`)
Add at method entry:
- `Lcom/android/server/devicepolicy/DevicePolicyCacheImpl;` → `isScreenCaptureAllowed(I)Z`: if `KaoriosHook;->isSecureFlag()Z`, `const/4 v0, 0x1` and `return v0`.
- `Lcom/android/server/wm/WindowState;` → `isSecureLocked()Z`: if `isSecureFlag()`, `const/4 v0, 0x0` and `return v0`.
- `Lcom/android/server/wm/WindowState;` → `setSecureLocked(Z)V`: if `isSecureFlag()`, `return-void`.
- `Lcom/android/server/wm/WindowManagerService;` → `captureDisplay(...)V` *(if present)*: right after `notAllowCaptureDisplay(...)Z` + `move-result vY`, if `isSecureFlag()`, set `const/4 vY, 0x0`.

### E. FakeGApps / microG (`services.jar` — standalone, only if using microG)
In `Lcom/android/server/pm/ComputerEngine;`:
1. Rename the stock `generatePackageInfo(Lcom/android/server/pm/pkg/PackageStateInternal;JI)Landroid/content/pm/PackageInfo;` to `.method private generatePackageInfo$kaoriosOrig(...)`.
2. Add a wrapper with the original signature:
```smali
.method public generatePackageInfo(Lcom/android/server/pm/pkg/PackageStateInternal;JI)Landroid/content/pm/PackageInfo;
    .locals 1
    invoke-direct/range {p0 .. p4}, Lcom/android/server/pm/ComputerEngine;->generatePackageInfo$kaoriosOrig(Lcom/android/server/pm/pkg/PackageStateInternal;JI)Landroid/content/pm/PackageInfo;
    move-result-object v0
    if-eqz v0, :cond_0
    invoke-static {v0, p2, p3}, Landroid/security/kaorios/KaoriosHook;->spoofFakeGAppsPackageInfo(Landroid/content/pm/PackageInfo;J)Landroid/content/pm/PackageInfo;
    move-result-object v0
    :cond_0
    return-object v0
.end method
```

---

## Part 4 — Repacking & Bootloop Checklist

1. **Android 15 only (SDK 35):** if `smali` fails on `invoke-custom`, replace the failing record `equals`/`hashCode`/`toString` bodies with simple `0` / `null` returns.
2. **Android 17 (SDK 37):** remove `final` from `Build.smali` String fields (`BRAND`, `DEVICE`, `FINGERPRINT`, `MODEL`, `PRODUCT`, `HARDWARE`, `ID`, `MANUFACTURER`, `TAGS`, `TYPE`, `USER`, `*_FOR_ATTESTATION` → set `= null`) and `TIME:J` (**keep `SDK_INT` `final`**); remove `final` from `RELEASE*`, `SECURITY_PATCH`, and `DEVICE_INITIAL_SDK_INT` in `Build$VERSION.smali`.
3. **Repacking `.jar`:** keep the stock DEX version, pack all `classes*.dex` as **STORE (uncompressed)** with **4-byte alignment**, and preserve the stock `res/*.mime.types` files (corrupting them crashes `MediaProvider`).
4. **Native library:** place the matching ABI `libkaoripif.so` in `/system/lib64/libkaoripif.so` (and `/system/lib/libkaoripif.so` for 32-bit; for x86/x86_64 emulators, take it from `kaoripif/x86_64/` or `kaoripif/x86/`).
