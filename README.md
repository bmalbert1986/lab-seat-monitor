# Lab Seat Monitor

Painel local para laboratório de informática: quem está online, cruzamento com **OCS Inventory** e aviso de disco baixo.

Projeto de portfólio — ambiente de campus genérico, **sem vínculo institucional**.

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white" />
  <img alt="Flutter" src="https://img.shields.io/badge/Flutter-Windows-02569B?style=flat-square&logo=flutter&logoColor=white" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-1F8A5B?style=flat-square" />
</p>

## Screenshots

Interface web em `http://127.0.0.1:8787`:

**Máquinas** — mapa da sala + tabela após varrer IPs:

![Máquinas](screenshots/01-maquinas.png)

**Configuração** — OCS e salas (senha mascarada):

![Config](screenshots/02-config.png)

## O que faz

| Capacidade | Detalhe |
|------------|---------|
| Ping da sala | Online/offline + latência nos IPs cadastrados |
| OCS Inventory | API REST `/ocsapi/v1` — hostname, SO, GB livres |
| Cruzamento | Casa ping com inventário por IP/MAC |
| Disco baixo | Aviso se livre &lt; 15 GB (quando o OCS informar) |
| Mapa | Planta genérica azul/preto (sem logos) |

## Subir o painel

```bat
cd web_localhost
start_localhost.bat
```

Abra [http://127.0.0.1:8787](http://127.0.0.1:8787).  
Config local: `C:\SalaMonitor\web_config.json` (não versionado).

### API

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/health` | App + status OCS |
| GET | `/api/config` | Config sem senha |
| GET | `/api/salas` | Salas |
| GET | `/api/ocs/computers` | Inventário OCS |
| GET | `/api/sala/{id}/scan` | Ping + cruzamento |

## Estrutura

| Pasta | Conteúdo |
|-------|----------|
| `web_localhost/` | Painel FastAPI + cliente OCS |
| `lib/` | App Flutter Windows (opcional) |
| `Docs/` | Notas e tutorial |
| `screenshots/` | Prints da UI |

## Privacidade

- Sem logos institucionais  
- IPs de exemplo fictícios (`10.0.0.x`)  
- Senhas só no arquivo local de config  

## Licença

[MIT](LICENSE) © 2026 [bmalbert1986](https://github.com/bmalbert1986)
