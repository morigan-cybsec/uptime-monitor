## O quê
<!-- Uma frase: o que este PR muda. Um PR = uma mudança só. -->

## Por quê
<!-- O problema ou a necessidade. Feche a issue com: Closes #N -->

## Evidência
<!-- Prova de que funciona: saída de teste, print ou medição. Sem evidência, não há revisão. -->

## Tipo e versão
<!-- Tipo do commit (feat, fix, docs, chore, ci, test, refactor; com ! se quebra) e o efeito na versão.
     Sequência: quem usa percebe? Quebra? Capacidade nova? Correção? -->

## Checklist de revisão

### Design
- [ ] O PR faz uma coisa só, e o título cobre tudo o que está no diff
- [ ] A mudança está no lugar certo, sem lógica duplicada

### Clareza
- [ ] Os nomes explicam a intenção sem precisar de comentário
- [ ] Quem nunca viu o código entende o diff só lendo o PR

### Testes
- [ ] Todo comportamento novo ou alterado tem teste
- [ ] Os testes conferem resultado (assert), não só executam linhas
- [ ] Nenhum teste depende de rede, relógio ou ordem não controlados

### Segurança
- [ ] Nenhum segredo, token, .env ou URL real no diff
- [ ] Entrada de fora (config, usuário, resposta HTTP) é validada antes de ser usada
- [ ] Permissões no mínimo necessário (workflow, token, credenciais)
- [ ] Actions de terceiros fixadas pelo SHA
- [ ] Autorização checada no servidor/código, nunca só na interface ou no prompt

### Versão
- [ ] O tipo no título bate com o efeito em quem usa
- [ ] Quebra de contrato (API, config ou valor padrão) está marcada com `!`
