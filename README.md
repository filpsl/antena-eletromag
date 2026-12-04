# Medidor de Sinal Wi-Fi

App Android para medir a intensidade do sinal Wi-Fi (RSSI, em dBm). Foi feito para ajudar a levantar o **diagrama de radiação de uma antena**.

- Mostra o RSSI em tempo real, com uma barra de qualidade e a tendência (subindo, caindo ou estável).
- **Apita** conforme a intensidade. Quanto mais forte o sinal, mais rápido e mais agudo é o bipe.
- O **intervalo de leitura** é ajustável de **0,2 s a 2 s**.
- Mostra mínimo, média e máximo das leituras, com um botão "Zerar" para recomeçar.
- Deixa a tela ligada enquanto o app estiver aberto.

| Medidor | Diagrama de radiação (simulado no PC) |
|---|---|
| ![](docs/tela-conectado.png) | ![](docs/tela-diagrama.png) |

## Os dois modos

| | **Rede conectada** (recomendado) | **Scan (por nome)** |
|---|---|---|
| O que mede | A rede em que o celular está conectado | Qualquer rede visível, escolhida pelo nome |
| Precisa conectar? | Sim | Não |
| Velocidade | Rápida, 200 ms funciona | O Android limita a ~4 scans a cada 2 min* |
| Configuração | Conectar no Wi-Fi da antena e abrir o app | Tocar em "Atualizar lista" e escolher a rede |

\* **Como liberar o scan rápido no Samsung:** vá em Configurações → Sobre o telefone → Informações do software e toque 7 vezes em "Número de compilação" para ativar as Opções do desenvolvedor. Depois, em Opções do desenvolvedor, procure a opção de **limitação (ou controle) de busca por Wi-Fi** ("Wi-Fi scan throttling") e **desligue**. Mesmo assim, cada scan leva de 2 a 4 s, então nesse modo a leitura nunca fica mais rápida que isso. O app mostra a idade de cada leitura.

**Observação:** mesmo no modo conectado, alguns celulares só atualizam o RSSI a cada 1 a 3 s. Se em 200 ms aparecer o mesmo valor várias vezes seguidas, isso é limitação do aparelho, não do app.

## Instalar no celular

1. No celular, abra a página **Releases** deste repositório (link "latest") e baixe o arquivo `.apk`.
2. Abra o arquivo. Se aparecer um aviso, permita "instalar apps desta fonte".
3. Na primeira vez que abrir o app, **aceite a permissão de Localização / Dispositivos próximos**. O Android exige essa permissão para mostrar o nome das redes e os resultados de scan. A **Localização do celular também precisa estar ligada** para o modo Scan funcionar.

## Diagrama de radiação (aba "Diagrama de radiação")

Gráfico polar ao vivo: o **ângulo** vem do sensor de rotação do celular (giroscópio) e o **raio** é o RSSI (centro = -90 dBm, borda = -30 dBm). A bolinha vermelha mostra a medição atual e gira junto com o celular; cada leitura gravada vira um ponto azul. O círculo amarelo marca o pico.

1. Aponte o celular para a direção que deve ser 0° e toque em **Zerar ângulo**. Isso também limpa o diagrama.
2. Toque em **Gravar** e gire o celular **devagar** (uma volta em uns 30 a 60 s), mantendo-o sempre na mesma posição: deitado, ou sempre em pé.
3. As leituras são agrupadas em fatias de 5°, e cada fatia mostra a média. Dar mais de uma volta melhora a média.
4. **Salvar CSV** gera `Download/diagrama_<data>.csv` com as colunas ângulo, RSSI médio (dBm), RSSI normalizado (dB, 0 no pico) e nº de leituras. **Salvar imagem** gera um PNG do gráfico na mesma pasta.

Dicas:
- Use o modo **Rede conectada** com intervalo de 0,2 a 0,5 s. No modo Scan as leituras demoram segundos e saem atrasadas em relação ao ângulo.
- O giroscópio não sabe onde fica o norte e pode "derivar" alguns graus depois de vários minutos. Se isso acontecer, zere o ângulo de novo antes de cada medição.
- O corpo de quem segura o celular atenua o sinal. Para medir com mais precisão, apoie o celular numa base giratória ou num banquinho de girar.

## Como o APK é gerado

A cada `push` na branch `main`, o GitHub Actions (`.github/workflows/build-apk.yml`) faz o seguinte:

1. Roda os testes de `tests/`.
2. Compila o APK com o [Buildozer](https://github.com/kivy/buildozer). O primeiro build leva cerca de 20 min; os seguintes são mais rápidos por causa do cache.
3. Publica o APK na release `latest` e também como artefato do workflow.

Você pode disparar o build manualmente em **Actions → Gerar APK → Run workflow**.

## Estrutura

| Arquivo | Função |
|---|---|
| `main.py` | Interface (Kivy) e loops de leitura e de bipe |
| `wifi_reader.py` | Acesso ao `WifiManager` do Android via pyjnius, mais um simulador para rodar no PC |
| `beeper.py` | Bipes com o `ToneGenerator` do Android |
| `logic.py` | Funções puras: conversão dBm → qualidade, intervalo do bipe, estatísticas, ângulo a partir do quatérnio, fatias do diagrama |
| `orientation.py` | Sensor de rotação do Android (giroscópio) via pyjnius |
| `polar_plot.py` | Gráfico polar desenhado no canvas do Kivy |
| `exporter.py` | Salva CSV/PNG na pasta Download (MediaStore) |
| `buildozer.spec` | Configuração do APK (permissões, versão do Android) |

Para rodar no PC (com sinal simulado): `pip install kivy && python main.py`.
