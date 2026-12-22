# Brisa para Windows x64

[Baixar a versão portátil para Windows 10 e 11](https://github.com/walkerzito/Brisa/releases/download/windows-1.0.0/Brisa-Windows-x64.zip)

Extraia a pasta inteira antes de abrir Brisa.exe. O executável é uma versão inicial sem certificado de editor. Veja Leia-me.txt para as instruções de uso.

Para executar o código no Windows, use Python 3.12 x64 com Microsoft Edge WebView2. Dentro desta pasta, execute no PowerShell

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe teste_login.py
.venv\Scripts\python.exe teste.py
.venv\Scripts\pythonw.exe windows_app.py
```

O lançador em C abre runtime/pythonw.exe com windows_app.py. O pacote portátil contém o Python embarcado, as dependências, Brisa.ico, a interface e os módulos Python em runtime.
