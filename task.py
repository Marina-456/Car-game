import pygame
import random
import heapq
import multiprocessing


width, hight = 800, 800    # ширина, высота
rows, cols = 40, 40         # ряды, колонки
cell = min(width//cols, hight//rows)    #размер клеток пропорционален размерам окна
obstractles = set()     # создание множества, в котором будут координаты препятствий


#подготовка функций
def draw_grid(screen):
    # функция для отрисовки сетки
    for x in range(0, width, cell):     # вертикальные линии от начала, до конца ширины окна с шагом в ширину клетки
        pygame.draw.line(screen, (215, 215, 215), (x, 0), (x, hight))
    
    for y in range(0, hight, cell):     # горизонтальные линии от начала, до конца высоты окна с шагом в ширину клетки
        pygame.draw.line(screen, (215, 215, 215), (0, y), (width, y))


def select_obstacle():
    # функция для выбора клеток, которые будут препятствиями
    obstractles.clear() # очистка множества
    for x in range(rows):
        for y in range(cols):
            if (x,y) == (0,0):  # исключение для клетки старта
                continue
            if random.random() < 0.2:   # шанс препятствия
                obstractles.add((x, y))


def create_grid(rows, cols, obstractles):
    # функция для создания двумерного списка для алгоритма, представляющий сетку, где True - есть путь (свободно), False - нет пути (препятствие)
    grid = [[True for _ in range(cols)] for _ in range(rows)]  # Изначально все ячейки свободны (есть путь)
    for (x, y) in obstractles:
        grid[x][y] = False  # Отмечаем ячейки с препятствиями как False
    return grid


def draw_obstacle(screen):
    for (x,y) in obstractles:
        rect = pygame.Rect(x*cell, y*cell, cell, cell) # создание объекта (прямоунольника), где x — номер столбца в сетке, а y — номер строки
        pygame.draw.rect(screen, (20, 20, 20), rect)


def heuristic(a, b):
    # вычисляем манхэттенское расстояние между точками a и b
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(grid, start, goal):
    rows, cols = len(grid), len(grid[0])    # размеры сетки
    open_set = []   # инициализация открытого списка (не рассмотренные клетки)
    heapq.heappush(open_set, (0+heuristic(start, goal), 0, start))
    came_from = {} # cловарь, хранящий информацию о том, из какой клетки мы пришли в данную клетку (для восстановления пути)
    g_score = {start: 0} # cловарь, хранящий стоимость пути от стартовой клетки до каждой клетки

    while open_set:     # пока есть не рассмотренные клетки
        current_f, current_g, current_coord = heapq.heappop(open_set)   #извлекаем клетку с наименьшим приорететом
        
        if current_coord == goal:
        # если извлеченная клетка — цель
            path = [] # инициализация списка пути

            while current_coord in came_from:
            # восстановление пути, движение от цели к старту
                path.append(current_coord)
                current_coord = came_from[current_coord]    # переход к родительской клетке
            
            path.append(start)
            path.reverse()  # 'переворачиваем путь', чтобы получить список от старта к цели
            return path
        
        neighbors = [(current_coord[0]+dx, current_coord[1]+dy) for dx, dy in [(-1,0), (1,0),(0,-1),(0,1)]]
        # получение списка соседних клеток; current_coord — текущие координаты (x, y), dx, dy — "delta x" и "delta y", т.е. смещение по осям на соседние клетки
        
        for neighbor in neighbors:
            x, y = neighbor     # получение координат соседней клетки
            
            if (0<=x<rows) and (0<=y<cols) and (grid[x][y]):
            # проверка, чтобы номер строки(x) не выходил за пределы; чтобы номер столбца(y) не выходил за пределы; чтобы клетка не была препятствием (grid[x][y] == True)
                pre_g = current_g + 1     # вычисление предварительной стоимости пути до соседней клетки
                
                if (neighbor not in g_score) or (pre_g < g_score[neighbor]):
                # проверка на посещение этой клетки или если найден более короткий путь до клетки
                    g_score[neighbor] = pre_g   # обновление стоимости пути
                    f = pre_g + heuristic(neighbor, goal)   # вычисление f-score (общей стоимости пути)
                    heapq.heappush(open_set, (f, pre_g, neighbor))  # добавление клетки в открытый список
                    came_from[neighbor] = current_coord     # записываем из какой клетки пришли
        
    return None
    # если путь не найден


class Car(pygame.sprite.Sprite):
    def __init__(self, start_pos, goal_pos, grid, cell_size):     # start_pos — координаты (x, y) стартовой позиции; path — ; cell_size — размер одной клетки игрового поля в пикселях
        pygame.sprite.Sprite.__init__(self)

        self.cell_size = cell_size

        self.image = pygame.Surface((cell_size, cell_size))   # создаем спрайт по размеру клетки
        self.image.fill((80, 120, 80))
        
        self.rect = self.image.get_rect()   # создания прямоугольника для спрайта
        self.rect.center = pygame.Vector2(start_pos[0] * cell_size + cell_size / 2,     # поиск центра клетки для машинки
                                          start_pos[1] * cell_size + cell_size / 2)
        
        self.speed = 5  # пиксели за кадр

        self.grid = grid
        self.start = start_pos
        self.goal = goal_pos
        self.start_pos = start_pos
        self.pos = pygame.Vector2(self.rect.center)

        self.path = astar(grid, start_pos, goal_pos) or []  # вычисление пути с помощью алгоритма А*; если путь не найден, список будет пуст
        self.path_id = 0    # индекс текущей клетки

    def update(self):
        # функция для 'движения' машины
        if not self.path or self.path_id >= len(self.path):
        # если путь отсутствует или пройден
            return  # выход из функции
        
        target_cell = self.path[self.path_id]   # получение целевой клетки
        target_pos = pygame.Vector2(target_cell[0] * self.cell_size + self.cell_size / 2,   # вычисление центра целевой клетки
                                    target_cell[1] * self.cell_size + self.cell_size / 2)
        
        vector = target_pos - self.pos    # вычисление направления от текущей позиции к целевой
        distance = vector.length()      # расстояние между текущей позицией и целевой

        if distance < self.speed:
        # если расстояние до целевой клетки меньше скорости
            self.pos = target_pos   # то перемещаем спрайт на эту клетку
            self.path_id += 1
        else:
            vector = vector.normalize()     # нормализация вектора, т.е. он будет равен 1
            self.pos += vector * self.speed     # 'движение' спрайта со скоростью speed в направлении цели

        self.rect.center = (round(self.pos.x), round(self.pos.y))   # обновление прямоугольника вокруг спрайта

    
    def get_current_cell(self):
    # функция для получения клетки, в которой находится спрайт
        return (int(self.pos.x // self.cell_size), int(self.pos.y // self.cell_size))

    
    def set_goal(self, new_goal):
    # функция для установки цели
        self.goal = new_goal
        current_cell = self.get_current_cell() #  получаем текущую клетку
        self.path = astar(self.grid, current_cell, new_goal) or []  # вычисление нового пути от текущей позиции
        self.path_id = 0  # сброс индекса
    

    def reset_start(self):
    # функция для возвращения спрайта на стартовую позицию после перегенерации
        self.pos = pygame.Vector2(self.start_pos[0] * self.cell_size + self.cell_size / 2,
                                  self.start_pos[1] * self.cell_size + self.cell_size / 2)
        self.rect.center = self.pos
        self.path_id = 0
        self.path = astar(self.grid, self.start_pos, self.goal) or []
        self.set_goal(self.goal)


#основной цикл 
def run_pygame(queue):
    pygame.init()

    start = (0, 0)
    goal = (0, 0)
    
    screen = pygame.display.set_mode((width, hight))
    clock = pygame.time.Clock()
    
    all_sprites = pygame.sprite.Group()

    select_obstacle()
    grid_map = create_grid(rows, cols, obstractles)
    car = Car(start, goal, grid_map, cell)
    all_sprites.add(car)    # инициализируем спрайт и добавляем в группу

    running = True
    paused = False

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if not queue.empty():
            message = queue.get()
            if isinstance(message, dict) and 'type' in message:
                if message['type'] == 'set_goal':
                    car.set_goal((message['x'], message['y']))
                elif message['type'] == 'reset_map':
                    select_obstacle()
                    grid_map = create_grid(rows, cols, obstractles)
                    car.grid = grid_map
                    car.reset_start()
                    car.set_goal(car.goal)
                elif message['type'] == 'control':
                    if message['command'] == 'pause':
                        paused = True
                    elif message['command'] == 'start':
                        paused = False

        status = "moving"
        if not car.path:
            status = "path not found"
        elif car.get_current_cell() == car.goal:
            status = "arrived"
        elif paused:
            status = "paused"

        game_data = {
            "position": car.get_current_cell(),
            "goal": car.goal,
            "status": status,
            "path_length": len(car.path)
        }

        try:
            queue.put(game_data)
        except Exception as e:
            print(f"Error putting data to queue: {e}")
            running = False  # Exit the game loop if there's an error
            break

        screen.fill((245, 245, 245))
        draw_grid(screen)
        draw_obstacle(screen)

        if not paused:
            all_sprites.update()
        all_sprites.draw(screen)

        pygame.display.flip()
        clock.tick(10)
    pygame.quit()
