import rclpy

from .utils import Navegador, bfs, para_direcoes


def achar(grid, letra):
    for lin, linha in enumerate(grid):
        for col, x in enumerate(linha):
            if x == letra:
                return (lin, col)
    return None


def main():
    rclpy.init()
    nav = Navegador()
    nav.resetar()  # garante que o robô começa do início
    grid = nav.pegar_mapa()
    inicio, alvo = achar(grid, 'r'), achar(grid, 't')
    caminho = bfs(lambda p: grid[p[0]][p[1]], inicio, alvo)
    rota = para_direcoes(caminho)
    nav.get_logger().info(f'Início {inicio}, alvo {alvo}')
    nav.get_logger().info(f'Rota ótima (BFS): {len(rota)} passos: {rota}')
    for d in rota:
        ok, pos = nav.mover(d)
        if not ok:
            nav.get_logger().error(f'Falhou ao mover {d} em {pos}')
            break
    else:
        nav.get_logger().info(f'Chegou ao alvo em {pos}!')
    nav.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
