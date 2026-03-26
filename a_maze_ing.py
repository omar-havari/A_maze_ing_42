# Importing pygame for visuals generation
import pygame

# Initializing a maze demo
pygame.init()
CELL_SIZE = 20
maze = [
    [0, 1, 0, 0, 0],
    [0, 1, 0, 1, 1],
    [0, 0, 0, 1, 0],
    [0, 1, 0, 0, 0],
]

# Setting maze;s dimensions
width = len(maze[0]) * CELL_SIZE
height = len(maze) * CELL_SIZE
win = pygame.display.set_mode((width, height))
pygame.display.set_caption("Maze")

# Drawing maze
for y, row in enumerate(maze):
    for x, cell in enumerate(row):
        color = (255, 255, 255) if cell == 0 else (0, 0, 0)
        pygame.draw.rect(win, color, (x*CELL_SIZE, y*CELL_SIZE, CELL_SIZE, CELL_SIZE))

pygame.display.flip()

# Wait until user closes window
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

# Quitting pygame to clean up resources
pygame.quit()
