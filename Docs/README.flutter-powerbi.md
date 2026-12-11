# Sala Monitor (Flutter Windows → Power BI)

App Windows em Flutter que coleta dados da máquina e da rede local e gera arquivos para o Power BI.

**Tutorial completo (coleta + Power BI):** veja `TUTORIAL.txt`

## O que coleta

- Hostname, usuário, IP, MAC, adaptador, velocidade do link
- Tráfego em GB (delta por intervalo)
- Perda de pacote (%) e latência (ms) via ping
- CPU, RAM, disco C:, uptime
- Hosts ativos na LAN (tabela ARP: IP + MAC)

## Como rodar

```bash
cd C:\Script\SalaMonitor
flutter pub get
flutter run -d windows
```

Para gerar instalável/executável:

```bash
flutter build windows
```

O `.exe` fica em:

`build\windows\x64\runner\Release\sala_monitor.exe`

## Uso rápido

1. Abra o app e clique em **Iniciar**
2. Ajuste a sala e o intervalo em **Configurações** (ex.: 30 s)
3. Opcional: defina pasta compartilhada (ex. `\\servidor\dados\SalaMonitor`)
4. Arquivos gerados:
   - `metricas_powerbi.csv` — histórico para Power BI
   - `hosts_rede.csv` — inventário IP/MAC
   - `ultimo_snapshot.json` — último estado

Pasta padrão (se não configurar):

`Documentos\SalaMonitor`

## Conectar no Power BI Desktop

1. **Obter dados → Texto/CSV**
2. Selecione `metricas_powerbi.csv`
3. Sugestão de visuais:
   - Cartão: `online` / hosts ativos
   - Cartão: soma de `gb_total_delta`
   - Linha: `ping_loss_pct` por `timestamp`
   - Linha: `ping_latency_ms` por `timestamp`
   - Tabela: `hostname`, `ip`, `mac`, `cpu_pct`, `ram_pct`

Para várias máquinas da sala: rode o app em cada PC apontando para a **mesma pasta compartilhada** (cada host acrescenta linhas no CSV).

## Push ao vivo (opcional)

1. No Power BI Service: **Criar → Streaming dataset → API**
2. Crie campos compatíveis (timestamp, hostname, ip, mac, ping_loss_pct, etc.)
3. Copie a **Push URL**
4. Cole em Configurações do app e ative **Enviar para Power BI (Push)**

## Campos do CSV

`timestamp,hostname,username,ip,mac,adapter_name,online,bytes_received,bytes_sent,gb_received_delta,gb_sent_delta,gb_total_delta,ping_target,ping_loss_pct,ping_latency_ms,cpu_pct,ram_pct,disk_pct,uptime_hours,link_speed_mbps,sala`
