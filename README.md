# Painel de Pedidos Gooki (página estática)
Página estática que conversa com o Apps Script (`?action=hello|list|add|setStatus`). A chave de acesso NÃO fica neste repositório: ela vai no link (`?k=...`).
Proteção de aparelhos (opcional, só vale quando o painel é configurado com PAREAMENTO = ligado): o aparelho precisa ser liberado no App Gooki com um código de 6 dígitos. O token fica em `localStorage` (`gooki_tok_*`), compartilhado com o App Gooki porque as duas páginas estão no mesmo endereço-base do GitHub Pages.
Fonte: `src/Index.src.html` + `src/build.py` (gera `index.html`).
