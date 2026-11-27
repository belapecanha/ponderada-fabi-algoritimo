# O que a Parte 1 e a Parte 2 usam em comum: a BFS, a conversão de caminho em comandos e o Navegador, que conversa com o simulador pelo ROS.
from collections import deque
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from cg_interfaces.srv import MoveCmd, GetMap, Reset
from cg_interfaces.msg import RobotSensors

# Direção -> (Δlinha, Δcoluna). A ordem define a ordem de vizinhos da busca.
DIRS = {'up': (-1, 0), 'down': (1, 0), 'left': (0, -1), 'right': (0, 1)}
INV = {v: k for k, v in DIRS.items()}  # (Δlinha, Δcoluna) -> direção


def bfs(celula, inicio, alvo):
    # Acha o caminho mais curto de inicio até alvo.
    # celula(pos) diz o que tem na posição: 'b' é parede, '?' é desconhecido, o resto é livre.

    pai = {inicio: None}
    fila = deque([inicio])
    while fila:
        atual = fila.popleft()
        if atual == alvo:
            break
        for dl, dc in DIRS.values():
            viz = (atual[0] + dl, atual[1] + dc)
            if viz not in pai and celula(viz) not in ('b', '?'):
                pai[viz] = atual
                fila.append(viz)
    if alvo not in pai:
        return None
    caminho = [alvo]
    while pai[caminho[-1]] is not None:
        caminho.append(pai[caminho[-1]])
    return caminho[::-1]


def para_direcoes(caminho):
    return [INV[(b[0] - a[0], b[1] - a[1])] for a, b in zip(caminho, caminho[1:])]


class Navegador(Node):
    # Nó ROS que fala com o simulador culling_games.

    def __init__(self):
        super().__init__('navegador')
        self.move_cli = self.create_client(MoveCmd, '/move_command')
        self.map_cli = self.create_client(GetMap, '/get_map')
        self.reset_cli = self.create_client(Reset, '/reset')
        for cliente in (self.move_cli, self.map_cli, self.reset_cli):
            while not cliente.wait_for_service(timeout_sec=1.0):
                self.get_logger().info('Esperando o simulador (ros2 run cg maze)...')
        self.sensores = None
        self.create_subscription(RobotSensors, '/culling_games/robot_sensors',
                                 self._ao_receber_sensores, qos_profile_sensor_data)

    def _ao_receber_sensores(self, msg):
        self.sensores = msg

    def chamar(self, cliente, req):
        fut = cliente.call_async(req)
        rclpy.spin_until_future_complete(self, fut)
        return fut.result()

    def pegar_mapa(self):
        # Pede o mapa e remonta a matriz de letras, linha por linha.
        res = self.chamar(self.map_cli, GetMap.Request())
        h, w = int(res.occupancy_grid_shape[0]), int(res.occupancy_grid_shape[1])
        letras = list(res.occupancy_grid_flattened)
        return [letras[i * w:(i + 1) * w] for i in range(h)]

    def mover(self, direcao):
        # Anda uma casa. Devolve se deu certo e onde o robô ficou.
        res = self.chamar(self.move_cli, MoveCmd.Request(direction=direcao))
        return res.success, tuple(int(x) for x in res.robot_pos)

    def resetar(self):
        # Reinicia o mesmo mapa, com o robô de volta ao início.
        self.chamar(self.reset_cli, Reset.Request(is_random=False, map_name=''))
        time.sleep(0.5)  # o jogo só aplica o reset no próximo quadro

    def sensores_frescos(self, descartar=1):
        # Lê os 8 vizinhos. Joga fora a primeira mensagem, que pode ser de antes do passo.
        for _ in range(descartar + 1):
            self.sensores = None
            while self.sensores is None:
                rclpy.spin_once(self, timeout_sec=0.1)
        return self.sensores
