# Ponderada navegação autônoma - Fabi

## Como instalar e rodar

Eu precisei usar no Ubuntu 26.04 com ROS 2 Lyrical.

```bash
sudo apt install -y git build-essential ros-dev-tools python3-pygame
source /opt/ros/lyrical/setup.bash

git clone https://github.com/belapecanha/ponderada-fabi-algoritimo.git
cd ponderada-fabi-algoritimo/culling_games
colcon build
source install/setup.bash
```

O `build-essential` entra na lista porque o `cg_interfaces` gera código C++ a partir das mensagens. Sem `g++` o build quebra.

Cada parte roda com dois terminais abertos. Nos dois, antes de tudo precisamos rodar: `cd ponderada-fabi-algoritimo/culling_games && source install/setup.bash`.

```bash
# Terminal 1: o jogo
ros2 run cg maze -- --map 1.csv

# Terminal 2: escolha uma das partes
ros2 run navegacao parte1
ros2 run navegacao parte2
```

## Como funciona

O labirinto é uma matriz de 29x29 onde: `b` é parede, `f` é livre, `r` é o robô e `t` é o alvo e podemos tratar isso como um grafo. Esse grafo não possui pesos diferentes, então a rota ótima será a que tem menos passos.

O código está em três arquivos:

```
culling_games/src/navegacao/navegacao/
├── utils.py  
├── parte1.py
└── parte2.py
```

Uso utils para unir as funções que os dois arquivos usam, isso, deixa a comparação justa, garantindo que se as rotas sairem iguais, a única diferença entre as partes é o mapa.

### Parte 1: navegação com mapa

1. Pede o mapa inteiro pelo serviço `/get_map`, que devolve as letras numa lista só e remonta a matriz.
2. Acha onde estão o robô e o alvo.
3. Roda uma BFS (busca em largura) do robô até o alvo. A BFS anda em largura, observando uma camada do grafo por vez, então a primeira vez que ela encontra o alvo é o caminho com menos "pulos" e portanto, em um grafo sem pesos, o caminho ótimo.
4. Converte a lista de células em comandos (`up`, `down`, `left`, `right`) e manda um `/move_command` por passo.

### Parte 2: mapeamento do labirinto

Nessa parte o robô não recebe o mapa pronto. Ele só consegue observar o que há nas 8 células ao redor dele a partir dos sensores.

1. O mapa é um dicionário `mapa[(linha, coluna)] = letra`. O robô começa em (0, 0) e conta os próprios passos
2. A cada parada ele lê os sensores e anota as 8 vizinhas.
3. Para explorar, uso DFS: se existe vizinho livre ainda não visitado, ele anda até lá; se não, volta uma casa. 
4. A exploração só termina quando não sobra corredor sem visitar.
5. Só com o mapa completo o programa calcula a rota, com a mesma BFS da Parte 1. Depois reinicia o jogo (serviço `/reset`) e anda por ela até o alvo.

- Observação: o robô nunca entra na célula do alvo durante a exploração. No simulador, pisar no alvo encerra o jogo e todos os movimentos seguintes são ignorados. Ele vê o alvo pelos sensores, anota e desvia.

#### Por que DFS para explorar e BFS para calcular a rota

As duas buscas visitam as células em ordens diferentes. A BFS anda em ondas: primeiro tudo que está a 1 passo do início, depois tudo a 2 passos, e assim por diante. Na prática ela alterna entre todos os corredores ao mesmo tempo. A DFS entra num corredor e vai até o fim, e só volta quando bate num beco sem saída.

Quando a busca roda na memória, como no cálculo da rota, pular de um corredor para outro não custa nada. Assim o BFS consegue encontrar o caminho mais rápido. No entanto, na exploração, visitar uma célula quer dizer levar o robô até ela, porque é dali que os sensores enxergam. Usando BFS o robô teria que mudar de corredor cada vez que fosse checar o próximo ponto de seguimentos diferentes que estão na mesma camada, fazendo ele gastar mais tempo.


## Comprovação: o mapa construído basta

Para conferir, rodei as duas partes no mesmo mapa e comparei o tamanho das rotas. Na Parte 1 a BFS recebe o labirinto inteiro. Como o grafo não tem pesos, o primeiro caminho que ela acha até o alvo é o mais curto, então os 102 passos do mapa 1 são o mínimo possível.

A Parte 2 usa a mesma função, só que em cima do mapa que o robô montou. O robô só marca como livre o que os sensores viram livre, então toda rota desse mapa existe no labirinto de verdade. Isso quer dizer que ela não pode ser mais curta que 102: se fosse, a Parte 1 teria achado esse caminho menor. O melhor que o mapa do robô consegue é empatar com 102, e foi o que aconteceu, então o mapa basta.


Logs reais no mapa 1 (lista de direções cortada):

```
# ros2 run navegacao parte1
[navegador]: Início (1, 1), alvo (14, 14)
[navegador]: Rota ótima (BFS): 102 passos: ['down', 'down', 'down', ...]
[navegador]: Chegou ao alvo em (14, 14)!

# ros2 run navegacao parte2
[navegador]: Exploração: 780 movimentos, 841 células conhecidas
[navegador]: Rota no mapa construído: 102 passos: ['down', 'down', 'down', ...]
[navegador]: Rota reproduzida a partir do mapa construído, robô em (14, 14)
```

As duas dão 102 passos, e nas duas o robô termina em (14, 14), que é o alvo. 
