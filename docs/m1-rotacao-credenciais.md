# M1 — Troca das credenciais de produção do SGA

Roteiro da fase M1 do plano de migração para o monorepo `edtech`. Quem executa é o dono do servidor, no terminal SSH da VPS do `sgaes.tech`.

**Regras:** nenhuma senha, chave ou token vai para chat, issue, commit ou print. Os comandos abaixo geram os valores no próprio servidor. Guarde cada valor só no gerenciador de senhas e no Dokploy. Ao terminar, rode `clear` para limpar a tela.

## 0. Antes de começar

- O site e o painel `admin.sgaes.tech` precisam responder. Se não responderem, rode e mostre a saída (não tem segredo):

  ```bash
  docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
  docker service ls
  ```

- Anote os nomes dos containers do SGA: o banco (imagem `postgres:16-alpine`) e a API. Nos comandos abaixo, troque `<db>` e `<api>` por esses nomes.

## 1. Acesso ao servidor (root/SSH)

1. Troque a senha do root com `passwd`. Ao digitar, nada aparece na tela; o comando pede a senha duas vezes.
2. Confira quem entra por chave com `ssh-keygen -lf /root/.ssh/authorized_keys`. Cada linha é uma chave pública. Remova de `/root/.ssh/authorized_keys` as chaves que você não reconhece.
3. No painel da Hostinger, troque a senha da conta e ligue a verificação em duas etapas, se ainda não estiver ligada.

## 2. Senha do PostgreSQL

O banco já existe, então trocar `POSTGRES_PASSWORD` só no Dokploy não muda nada no banco: a API perderia a conexão. A ordem certa é trocar primeiro dentro do banco e depois no Dokploy.

```bash
NOVA=$(openssl rand -hex 24)
printf "ALTER USER postgres PASSWORD '%s';\n" "$NOVA" | docker exec -i <db> psql -U postgres -d sga -v ON_ERROR_STOP=1
echo "$NOVA"; unset NOVA
```

O comando deve mostrar `ALTER ROLE`. Copie o valor mostrado para o gerenciador de senhas e para `POSTGRES_PASSWORD`, na aba **Environment** do Dokploy. A API fica sem banco até o deploy do passo 4.

## 3. Chave JWT e seed

1. Gere uma chave nova com `openssl rand -hex 32` e coloque em `SECRET_KEY`, na aba **Environment** do Dokploy. A troca derruba todas as sessões abertas, inclusive as que tenham sido feitas com as contas de demonstração.
2. Confirme `RUN_SEED=false` na mesma aba.

## 4. Código novo e deploy

1. Mescle no `main` do `sgaes` o PR "fix: M1 — produção recusa chave fraca, seed e senhas de demonstração".
2. No Dokploy, clique em **Deploy**. Com o código novo, a API não sobe em produção com chave padrão ou curta, e o seed de demonstração recusa rodar.
3. Confira com `curl -s https://sgaes.tech/health`.

## 5. Sua conta individual

Antes de desligar as contas de demonstração, crie a sua conta. Sem ela, ninguém entra no sistema.

```bash
docker exec -it <api> python scripts/criar_usuario.py
```

O script pede nome, e-mail, perfil, escola (pode ficar vazio para a rede inteira) e a senha, duas vezes, sem mostrá-la. Entre em `https://sgaes.tech` com a conta nova.

## 6. Desligar as contas de demonstração

Confira se existe conta real e depois desligue as de demonstração. Nada é apagado: a senha delas passa a não aceitar nenhum valor.

```bash
docker exec <db> psql -U postgres -d sga -tAc "SELECT perfil, count(*) FROM sga.usuario WHERE email NOT LIKE '%@sga.local' GROUP BY perfil;"
docker exec <db> psql -U postgres -d sga -c "UPDATE sga.usuario SET senha_hash = 'desativada-m1' WHERE email LIKE '%@sga.local';"
```

O primeiro comando precisa mostrar pelo menos uma linha. O segundo mostra `UPDATE` seguido do número de contas desligadas.

## 7. Painel Dokploy

Troque a senha do administrador do Dokploy, no perfil do painel `admin.sgaes.tech`.

## 8. Evidência

Registre na issue de M1 do `sgaes`, **sem valores**:

- [ ] senha do root trocada e chaves SSH conferidas (data)
- [ ] senha da conta Hostinger trocada e verificação em duas etapas ligada
- [ ] senha do PostgreSQL trocada (`ALTER ROLE` ok, API conectada após deploy)
- [ ] `SECRET_KEY` nova e sessões antigas invalidadas
- [ ] `RUN_SEED=false` e PR M1 implantado
- [ ] conta individual criada e contas `@sga.local` desligadas (número do `UPDATE`)
- [ ] senha do administrador do Dokploy trocada
