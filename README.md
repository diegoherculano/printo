# Screenshot Tool

Ferramenta de captura de tela estilo Windows Snipping Tool.

## Uso

1. Execute `screenshot_tool.exe`
2. Pressione `Ctrl+Shift+S` (ou a hotkey configurada)
3. Arraste para selecionar uma área da tela
4. A imagem é salva automaticamente em PNG
5. O caminho do arquivo é copiado para o clipboard

## Configuração

Edite `config.json` para customize:

```json
{
  "save_path": "C:\\Users\\diegoh\\Screenshots",
  "wsl": false,
  "hotkey": ["ctrl", "shift", "s"]
}
```

- `save_path`: Pasta onde as screenshots serão salvas
- `wsl`: Converte caminhos para formato WSL (`/mnt/c/...`)
- `hotkey`: Array com as teclas da hotkey

### Hotkeys disponíveis

- `ctrl`, `shift`, `alt`, `win`
- Exemplo Win+Shift+W: `["win", "shift", "w"]`

## Menu Tray

Clique com botão direito no ícone do tray:
- **Config**: Abre config.json no Notepad
- **Sair**: Encerra a aplicação

## Instalação

Não requer Python ou dependências. O `.exe` é autocontido.

## Requisitos

- Windows 10/11
- Não requer nada além do .exe
