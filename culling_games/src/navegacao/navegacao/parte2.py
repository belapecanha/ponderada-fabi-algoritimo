# Parte 2: mapeia o labirinto sem pedir o mapa.
# O robô explora tudo com DFS e anota o que os sensores veem. Com o mapa completo,
# calcula a rota com BFS, reinicia o jogo e anda por ela.
# Uso: ros2 run navegacao parte2 (com `ros2 run cg maze` aberto em outro terminal)
import rclpy

from .utils import DIRS, INV, Navegador, bfs, para_direcoes

# Nome do campo no RobotSensors -> (Δlinha, Δcoluna)
VIZ8 = {'up': (-1, 0), 'down': (1, 0), 'left': (0, -1), 'right': (0, 1),
        'up_left': (-1, -1), 'up_right': (-1, 1),
        'down_left': (1, -1), 'down_right': (1, 1)}


def sentir(nav, mapa, pos):
    s = nav.sensores_frescos()
    for nome, (dl, dc) in VIZ8.items():
        mapa[(pos[0] + dl, pos[1] + dc)] = getattr(s, nome)
    mapa[pos] = 'f'


def rota_conhecida(mapa, inicio):
    # Rota até o alvo usando só o mapa construído. None se o alvo ainda não apareceu.
    alvo = next((p for p, x in mapa.items() if x == 't'), None)
    if alvo is None:
        return None
    return bfs(lambda p: mapa.get(p, '?'), inicio, alvo)


def explorar(nav):
    mapa, inicio = {}, (0, 0)  # coordenadas relativas ao ponto de partida
    sentir(nav, mapa, inicio)
    visitados, pilha, movs = {inicio}, [inicio], 0
    while pilha:  # mapeia tudo antes de calcular a rota
        atual = pilha[-1]
        prox = next(((nome, (atual[0] + dl, atual[1] + dc))
                     for nome, (dl, dc) in DIRS.items()
                     if mapa.get((atual[0] + dl, atual[1] + dc)) == 'f'
                     and (atual[0] + dl, atual[1] + dc) not in visitados), None)
        if prox:  # célula nova: anda (nunca entra no 't', pisar nele encerra o jogo)
            nome, viz = prox
            nav.mover(nome)
            visitados.add(viz)
            pilha.append(viz)
            sentir(nav, mapa, viz)
        else:  # beco sem saída: volta fisicamente uma casa
            pilha.pop()
            if not pilha:
                break
            anterior = pilha[-1]
            nav.mover(INV[(anterior[0] - atual[0], anterior[1] - atual[1])])
        movs += 1
    return mapa, inicio, movs


def main():
    rclpy.init()
    nav = Navegador()
    nav.resetar()
    mapa, inicio, movs = explorar(nav)
    caminho = rota_conhecida(mapa, inicio)
    if caminho is None:
        nav.get_logger().error('Explorou tudo e não achou rota até o alvo.')
    else:
        rota = para_direcoes(caminho)
        nav.get_logger().info(f'Exploração: {movs} movimentos, {len(mapa)} células conhecidas')
        nav.get_logger().info(f'Rota no mapa construído: {len(rota)} passos: {rota}')
        nav.resetar()  # robô volta ao início
        for d in rota:
            ok, pos = nav.mover(d)
        nav.get_logger().info(f'Rota reproduzida a partir do mapa construído, robô em {pos}')
    nav.destroy_node()
    rclpy.shutdown()
