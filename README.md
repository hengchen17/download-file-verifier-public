# 下載檔案驗證器

用 Ed25519 或 ML-DSA-65 對檔案的原始位元組簽章。下載者用事先確認的本機公鑰驗證檔案。文字檔與 ZIP 都可直接簽，ZIP 不需要先解壓縮。原有的 CLI 指令仍預設使用 Ed25519。

## 安裝

在專案根目錄執行。需要 Python 3.11 以上及支援 ML-DSA 的 `cryptography` 51.0.1 以上版本。

```sh
python -m pip install -r requirements.txt
```

## 本機驗簽介面

```sh
python verify_gui.py
```

選擇發行者使用的演算法，瀏覽並選取下載檔案、簽章檔及事先確認的本機公鑰，按下「驗證簽章」查看結果。介面在本機讀取這三個檔案。啟動介面需要 Python 的 Tkinter，可先執行 `python -m tkinter` 檢查。

## 用 Windows PowerShell 驗證 v2.0.0 下載檔

下載 `download-file-verifier-v2.zip`、`download-file-verifier-v2.zip.sig` 和 `publisher-ml-dsa-65.pub`，並透過你原先就信任的獨立管道向發行者核對完整指紋，例如當面確認或既有的可信私訊。 [公開版 v2.0.0 Release](https://github.com/hengchen17/download-file-verifier-public/releases/tag/v2.0.0)

這版使用 ML-DSA-65，公鑰的完整 SHA-256 指紋為 `d08adeed1f14de4c874a0a67be098590643834fc9799dde7dcb45976441c132b`。

把三個 Release 附件與你已信任且支援 ML-DSA-65 的 `file_verify.py` 放在同一個資料夾，並依專案 README 的「安裝」一節準備 Python 環境。請先確認透過獨立管道取得的完整指紋與下方 `$expected` 一致，再在該資料夾開啟 Windows PowerShell，整段複製執行。

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $publicKey = 'publisher-ml-dsa-65.pub'
    $expected = 'd08adeed1f14de4c874a0a67be098590643834fc9799dde7dcb45976441c132b'
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $publicKey).Hash.ToLowerInvariant()

    Write-Output "公鑰 SHA-256 指紋 $actual"
    if ($actual -cne $expected) {
        throw '公鑰指紋不符，已停止驗簽。請透過原先收到指紋的管道聯絡發行者。'
    }

    python .\file_verify.py verify .\download-file-verifier-v2.zip `
        .\download-file-verifier-v2.zip.sig $publicKey --algorithm ml-dsa-65
    if ($LASTEXITCODE -ne 0) {
        throw 'ZIP 驗簽未通過，請先不要使用該檔案。'
    }
}
```

只有下載公鑰的 SHA-256 與預期指紋完全一致，指令才會執行驗簽。顯示 `Signature valid.` 且結束碼為 `0` 表示驗簽成功。若指紋不同，請先聯絡發行者查證。

## 範例一｜改一行後，原簽章失效

專案附有 `hello.txt`、改過一行的副本、範例公鑰和原檔簽章。兩次使用同一份簽章和公鑰。

```sh
python file_verify.py verify examples/hello.txt examples/hello.txt.sig examples/publisher.pub
# Signature valid.（結束碼 0）

python file_verify.py verify examples/hello-modified.txt examples/hello.txt.sig examples/publisher.pub
# Signature invalid.（結束碼 1）
```

請保留範例原檔的位元組，包括換行字元。這把公鑰只用來重現範例。

## 範例二｜ZIP 和 SHA-256 一起被換掉

先在全新的 `demo-work` 資料夾建立發行者金鑰、封裝原始 ZIP 並簽章。`sign` 預設在原檔路徑後加上 `.sig`。用同一把公鑰驗證原始 ZIP，應顯示 `Signature valid.`。

```sh
python -c "from pathlib import Path; Path('demo-work').mkdir()"
python file_verify.py keygen demo-work/publisher.key demo-work/publisher.pub
python -m zipfile -c demo-work/tool.zip examples/hello.txt
python file_verify.py sign demo-work/tool.zip demo-work/publisher.key
python file_verify.py verify demo-work/tool.zip demo-work/tool.zip.sig demo-work/publisher.pub
```

以下用 `tool.zip` 和 `tool.zip.sha256` 模擬下載頁上的兩項內容。先刊登原始校驗碼，再用改過的文字重做 ZIP，最後改貼新 ZIP 的校驗碼。

```sh
python -c "from pathlib import Path; import hashlib; p = Path('demo-work/tool.zip'); p.with_suffix('.zip.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest(), encoding='ascii')"
python -c "from zipfile import ZipFile; z = ZipFile('demo-work/tool.zip', 'w'); z.write('examples/hello-modified.txt', 'hello.txt'); z.close()"
python -c "from pathlib import Path; import hashlib; p = Path('demo-work/tool.zip'); p.with_suffix('.zip.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest(), encoding='ascii')"
```

現在用下載頁的校驗碼核對 ZIP，再用原簽章與事先信任的公鑰驗證同一個 ZIP。

```sh
python -c "from pathlib import Path; import hashlib; p = Path('demo-work/tool.zip'); expected = p.with_suffix('.zip.sha256').read_text(encoding='ascii').strip(); print('SHA-256 matches:', hashlib.sha256(p.read_bytes()).hexdigest() == expected)"
# SHA-256 matches: True

python file_verify.py verify demo-work/tool.zip demo-work/tool.zip.sig demo-work/publisher.pub
# Signature invalid.（結束碼 1）
```

校驗碼確認下載的位元組和手上的預期值一致。驗簽確認這些位元組有對應私鑰的簽章，因此發行者身分取決於公鑰是怎麼確認的。

## 範例三｜用 ML-DSA-65 簽章及驗證

為這次示範建立新目錄。四個指令皆以 `--algorithm ml-dsa-65` 選用同一種演算法。

```sh
python -c "from pathlib import Path; Path('demo-work/mldsa').mkdir(parents=True)"
python file_verify.py keygen demo-work/mldsa/publisher.key demo-work/mldsa/publisher.pub --algorithm ml-dsa-65
python file_verify.py sign examples/hello.txt demo-work/mldsa/publisher.key demo-work/mldsa/hello.txt.sig --algorithm ml-dsa-65
python file_verify.py fingerprint demo-work/mldsa/publisher.pub --algorithm ml-dsa-65
python file_verify.py verify examples/hello.txt demo-work/mldsa/hello.txt.sig demo-work/mldsa/publisher.pub --algorithm ml-dsa-65
# Signature valid.（結束碼 0）
python file_verify.py verify examples/hello-modified.txt demo-work/mldsa/hello.txt.sig demo-work/mldsa/publisher.pub --algorithm ml-dsa-65
# Signature invalid.（結束碼 1）
```

要用介面重現這兩個結果，選擇 `ML-DSA-65`，使用同一份新產生的 `.sig` 和 `.pub`，分別選取原檔與修改版。此範例也需要支援 ML-DSA 的 `cryptography` 後端。若系統自行編譯的版本缺少 ML-DSA，請在安裝套件時使用 PyPI 提供的官方 binary wheel。

## 用 PowerShell 準備第二版發布檔

把 [`sign-release-v2.ps1`](sign-release-v2.ps1) 和[v2.0.0 Release 的 `download-file-verifier-v2.zip` 附件](https://github.com/hengchen17/download-file-verifier-public/releases/download/v2.0.0/download-file-verifier-v2.zip)放在同一個資料夾。腳本會核對該 ZIP 的 SHA-256。GitHub 的 **Code → Download ZIP** 會重新封裝原始碼，產生的 ZIP 無法通過這項核對。

先依「安裝」一節把 `cryptography` 裝進腳本要使用的 Python 環境。把以下兩個路徑改成你自己的同一對發布用私鑰和公鑰。私鑰應存放在儲存庫之外、限制存取的本機目錄。

```powershell
.\sign-release-v2.ps1 `
  -PrivateKey 'D:\Signing Keys\publisher.key' `
  -PublicKey 'D:\Signing Keys\publisher.pub'
```

腳本預設使用 `ml-dsa-65`。若使用 Ed25519 金鑰，在同一條指令加上 `-Algorithm ed25519`。若需要指定 Python 執行檔，可加上 `-PythonExecutable 'C:\Path\To\python.exe'`。也可用 `-OutputDirectory` 指定一個尚未建立的輸出目錄，其上層目錄須已存在。

腳本用指定的私鑰簽署 ZIP，再用指定的公鑰驗簽。驗簽成功後，預設在腳本旁建立 `release-v2`，其中有 `download-file-verifier-v2.zip`、`download-file-verifier-v2.zip.sig` 和 `publisher-ml-dsa-65.pub`。Ed25519 的公鑰檔名為 `publisher-ed25519.pub`。私鑰保留在原位置，既有輸出目錄不會被覆寫。

終端機的 `Public key SHA-256 fingerprint` 欄位會印出完整的 64 字元公鑰指紋。需要重算時，可在專案根目錄執行以下指令，並依實際演算法與公鑰路徑調整參數。

```powershell
python file_verify.py fingerprint 'D:\Signing Keys\publisher.pub' --algorithm ml-dsa-65
```

透過下載者原先就信任的獨立管道，例如當面確認或既有的可信私訊，提供版本、演算法、公鑰檔名和完整指紋。下載者先比對指紋，再用確認過的公鑰驗簽。這個腳本只在本機準備檔案，GitHub Release 由發布者另外建立。

## 發布與確認公鑰

1. 在 GitHub Release 附上 `tool.zip`、`tool.zip.sig` 和 `publisher.pub`，並標示使用的演算法。把發布用私鑰存放在自己控制、限制存取的本機目錄，放在 repository 之外。工具產生的私鑰檔為未加密格式。
2. 發行者和下載者各執行 `python file_verify.py fingerprint publisher.pub`。ML-DSA-65 公鑰需加上 `--algorithm ml-dsa-65`。工具會印出公鑰原始位元組的 SHA-256 十六進位指紋。下載者透過原先就信任的獨立管道取得演算法和完整指紋，例如當面確認或既有的可信私訊。
3. 完整指紋一致時，把確認過的公鑰保留在本機，再用 `python file_verify.py verify tool.zip tool.zip.sig publisher.pub` 驗證下載檔案。ML-DSA-65 驗簽也要加上 `--algorithm ml-dsa-65`。如果指紋不同，先向發行者查證。

GitHub README 和 Release 可以同時刊登指紋以便查閱。同一個帳號被入侵時，兩處可能一起被改。如果下載頁連同公鑰也被替換，獨立取得的指紋才能辨認原發行者的公鑰。

`verify` 的結束碼為 `0` 表示通過，`1` 表示簽章無效，`2` 表示參數、檔案、公鑰或後端有錯。`keygen` 和 `sign` 只建立新檔，避免覆寫既有金鑰或簽章。Ed25519 沿用 32 位元組的原始公私鑰與 64 位元組的原始簽章。ML-DSA-65 使用 PEM 編碼的 PKCS#8 私鑰、1,952 位元組的原始公鑰，以及 3,309 位元組的原始簽章。簽章與驗證會把整個檔案讀入記憶體，適合小型發行檔案。

## 測試

```sh
python -m unittest discover -s tests -v
```
