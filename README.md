# Brisa

Controle de ar-condicionado LG ThinQ para macOS, com conta do Brasil. O painel fica no floco de neve da barra de menus.

## Instalação

Com Python 3.12, execute `bash Instalar.command` na pasta do projeto. Mova Brisa.app de dist para Aplicativos. O token pessoal do ThinQ fica na memória durante a sessão. Nunca o publique em issues ou arquivos do projeto.

## Atualizações

A partir da versão 1.4.0, builds com sparkle.pub incluem Sparkle 2.11.0. O Brisa consulta o GitHub diariamente e permite buscar versões pelo clique direito no floco. Confirme a instalação quando o Sparkle oferecer. Versões anteriores precisam de uma instalação manual.

O Sparkle valida a assinatura Ed25519 do pacote. A assinatura local ad hoc do aplicativo não inclui certificado Apple Developer ID nem notarização. O Gatekeeper pode restringir builds baixados diretamente. Para a primeira instalação, prefira compilar localmente.

## Publicação pelo mantenedor

A configuração inicial registra BRISA_SIGNING_KEY nos segredos do GitHub Actions e inclui apenas a chave pública em sparkle.pub. Preserve o segredo e restrinja a escrita no repositório a pessoas de confiança. A perda da chave pode exigir reinstalação manual. Nunca inclua credenciais LG na compilação.

Para uma nova versão, aumente VERSION (exemplo 1.4.1), envie o commit para main e publique a tag correspondente (exemplo v1.4.1). O workflow gera pacotes e feeds separados para Apple Silicon e Intel e publica a release após os testes. Apenas criar um commit não distribui uma atualização.

[Versões](https://github.com/walkerzito/Brisa/releases) · [Compilações](https://github.com/walkerzito/Brisa/actions) · [Sparkle](https://sparkle-project.org/)

## Windows 10 e 11 (x64)

[Baixar Brisa para Windows](https://github.com/walkerzito/Brisa/releases/download/windows-1.0.0/Brisa-Windows-x64.zip) · [Instruções e código](windows/README.md)
