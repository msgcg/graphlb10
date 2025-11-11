import sys
import math
from typing import List, Tuple, Dict, Any

Point = Tuple[float, float]
Point3D = Tuple[float, float, float]
Color = Tuple[int, int, int]

class PPMImage:
    def __init__(self, width: int, height: int, max_val: int = 255):
        self.width = width
        self.height = height
        self.max_val = max_val
        self.pixels = [[[0, 0, 0] for _ in range(width)] for _ in range(height)]
    
    def set_pixel(self, x: int, y: int, color: Color) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            r = max(0, min(self.max_val, color[0]))
            g = max(0, min(self.max_val, color[1]))
            b = max(0, min(self.max_val, color[2]))
            self.pixels[y][x] = [r, g, b]
    
    def draw_line(self, x0: int, y0: int, x1: int, y1: int, color: Color) -> None:
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        
        while True:
            self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy
    
    def draw_point(self, x: int, y: int, color: Color, size: int = 1) -> None:
        for dy in range(-size, size + 1):
            for dx in range(-size, size + 1):
                if dx * dx + dy * dy <= size * size:
                    self.set_pixel(x + dx, y + dy, color)
    
    def save_ppm(self, filename: str) -> None:
        with open(filename, 'w') as f:
            f.write(f"P3\n")
            f.write(f"{self.width} {self.height}\n")
            f.write(f"{self.max_val}\n")
            
            for y in range(self.height):
                row = []
                for x in range(self.width):
                    r, g, b = self.pixels[y][x]
                    row.extend([str(r), str(g), str(b)])
                for i in range(0, len(row), 15):
                    f.write(" ".join(row[i:i+15]) + "\n")


class BezierCurve:
    @staticmethod
    def quadratic_bezier_step(points: List[Point], t: float) -> List[Point]:
        if len(points) != 3:
            raise ValueError("Для квадратичной кривой Безье требуется ровно 3 контрольные точки")
        
        p0, p1, p2 = points
        p1_1 = ((1 - t) * p0[0] + t * p1[0], (1 - t) * p0[1] + t * p1[1])
        p2_1 = ((1 - t) * p1[0] + t * p2[0], (1 - t) * p1[1] + t * p2[1])
        p1_2 = ((1 - t) * p1_1[0] + t * p2_1[0], (1 - t) * p1_1[1] + t * p2_1[1])
        
        return [p1_1, p2_1, p1_2]
    
    @staticmethod
    def cubic_bezier_step(points: List[Point], t: float) -> Dict[str, List[Point]]:
        if len(points) != 4:
            raise ValueError("Для кубической кривой Безье требуется ровно 4 контрольные точки")
        
        p0, p1, p2, p3 = points
        p1_1 = ((1 - t) * p0[0] + t * p1[0], (1 - t) * p0[1] + t * p1[1])
        p2_1 = ((1 - t) * p1[0] + t * p2[0], (1 - t) * p1[1] + t * p2[1])
        p3_1 = ((1 - t) * p2[0] + t * p3[0], (1 - t) * p2[1] + t * p3[1])
        
        p1_2 = ((1 - t) * p1_1[0] + t * p2_1[0], (1 - t) * p1_1[1] + t * p2_1[1])
        p2_2 = ((1 - t) * p2_1[0] + t * p3_1[0], (1 - t) * p2_1[1] + t * p3_1[1])
        
        p1_3 = ((1 - t) * p1_2[0] + t * p2_2[0], (1 - t) * p1_2[1] + t * p2_2[1])
        
        return {
            'level1': [p1_1, p2_1, p3_1],
            'level2': [p1_2, p2_2],
            'level3': [p1_3]
        }
    
    @staticmethod
    def bernstein(n: int, i: int, t: float) -> float:
        if i < 0 or i > n:
            return 0.0
        return math.comb(n, i) * (t ** i) * ((1 - t) ** (n - i))
    
    @staticmethod
    def evaluate_bezier_curve(control_points: List[Point], t: float) -> Point:
        n = len(control_points) - 1
        x, y = 0.0, 0.0
        
        for i in range(n + 1):
            b = BezierCurve.bernstein(n, i, t)
            x += b * control_points[i][0]
            y += b * control_points[i][1]
        
        return (x, y)


class BezierSurface:
    @staticmethod
    def bezier_surface_point(control_grid: List[List[Point3D]], u: float, v: float) -> Point3D:
        if not control_grid or not control_grid[0]:
            raise ValueError("Сетка контрольных точек не может быть пустой")
        
        n = len(control_grid) - 1
        m = len(control_grid[0]) - 1
        
        x, y, z = 0.0, 0.0, 0.0
        
        for i in range(n + 1):
            for j in range(m + 1):
                bu = BezierCurve.bernstein(n, i, u)
                bv = BezierCurve.bernstein(m, j, v)
                weight = bu * bv
                
                x += weight * control_grid[i][j][0]
                y += weight * control_grid[i][j][1]
                z += weight * control_grid[i][j][2]
        
        return (x, y, z)
    
    @staticmethod
    def generate_surface_points(control_grid: List[List[Point3D]], u_steps: int = 10, v_steps: int = 10) -> List[List[Point3D]]:
        if u_steps < 1 or v_steps < 1:
            raise ValueError("Количество шагов должно быть положительным")
        
        surface_points = []
        
        for i in range(u_steps + 1):
            u = i / u_steps
            row = []
            for j in range(v_steps + 1):
                v = j / v_steps
                point = BezierSurface.bezier_surface_point(control_grid, u, v)
                row.append(point)
            surface_points.append(row)
        
        return surface_points


class Visualization:
    @staticmethod
    def map_to_image_coords(point: Point, img_width: int, img_height: int, x_range: Tuple[float, float], y_range: Tuple[float, float]) -> Tuple[int, int]:
        x_min, x_max = x_range
        y_min, y_max = y_range
        
        if x_max == x_min:
            x_max = x_min + 1.0
        if y_max == y_min:
            y_max = y_min + 1.0
        
        x_norm = (point[0] - x_min) / (x_max - x_min)
        y_norm = (point[1] - y_min) / (y_max - y_min)
        
        x_img = int(x_norm * (img_width - 1))
        y_img = int((1 - y_norm) * (img_height - 1))
        
        return (x_img, y_img)
    
    @staticmethod
    def draw_control_polygon(img: PPMImage, control_points: List[Point], x_range: Tuple[float, float], y_range: Tuple[float, float], color: Color = (255, 0, 0)) -> None:
        if len(control_points) < 2:
            return
        
        for i in range(len(control_points) - 1):
            p1 = Visualization.map_to_image_coords(control_points[i], img.width, img.height, x_range, y_range)
            p2 = Visualization.map_to_image_coords(control_points[i+1], img.width, img.height, x_range, y_range)
            img.draw_line(p1[0], p1[1], p2[0], p2[1], color)
        
        for point in control_points:
            p_img = Visualization.map_to_image_coords(point, img.width, img.height, x_range, y_range)
            img.draw_point(p_img[0], p_img[1], (255, 255, 0), 2)
    
    @staticmethod
    def draw_bezier_curve(img: PPMImage, control_points: List[Point], x_range: Tuple[float, float], y_range: Tuple[float, float], steps: int = 100, color: Color = (0, 255, 0)) -> None:
        if len(control_points) < 2 or steps < 1:
            return
        
        prev_point = None
        for i in range(steps + 1):
            t = i / steps
            point = BezierCurve.evaluate_bezier_curve(control_points, t)
            p_img = Visualization.map_to_image_coords(point, img.width, img.height, x_range, y_range)
            
            if prev_point is not None:
                img.draw_line(prev_point[0], prev_point[1], p_img[0], p_img[1], color)
            
            prev_point = p_img
    
    @staticmethod
    def draw_quadratic_bezier_step(img: PPMImage, control_points: List[Point], t: float, x_range: Tuple[float, float], y_range: Tuple[float, float]) -> None:
        if len(control_points) != 3:
            raise ValueError("Для квадратичной кривой Безье требуется ровно 3 контрольные точки")
        
        Visualization.draw_control_polygon(img, control_points, x_range, y_range, (255, 0, 0))
        
        intermediate_points = BezierCurve.quadratic_bezier_step(control_points, t)
        p1_1, p2_1, p1_2 = intermediate_points
        
        p0_img = Visualization.map_to_image_coords(control_points[0], img.width, img.height, x_range, y_range)
        p1_img = Visualization.map_to_image_coords(control_points[1], img.width, img.height, x_range, y_range)
        p2_img = Visualization.map_to_image_coords(control_points[2], img.width, img.height, x_range, y_range)
        
        p1_1_img = Visualization.map_to_image_coords(p1_1, img.width, img.height, x_range, y_range)
        p2_1_img = Visualization.map_to_image_coords(p2_1, img.width, img.height, x_range, y_range)
        p1_2_img = Visualization.map_to_image_coords(p1_2, img.width, img.height, x_range, y_range)
        
        img.draw_line(p0_img[0], p0_img[1], p1_img[0], p1_img[1], (128, 128, 128))
        img.draw_line(p1_img[0], p1_img[1], p2_img[0], p2_img[1], (128, 128, 128))
        
        img.draw_line(p1_1_img[0], p1_1_img[1], p2_1_img[0], p2_1_img[1], (0, 0, 255))
        
        img.draw_point(p1_1_img[0], p1_1_img[1], (0, 255, 255), 2)
        img.draw_point(p2_1_img[0], p2_1_img[1], (0, 255, 255), 2)
        
        img.draw_point(p1_2_img[0], p1_2_img[1], (255, 255, 255), 3)
    
    @staticmethod
    def draw_cubic_bezier_step(img: PPMImage, control_points: List[Point], t: float, x_range: Tuple[float, float], y_range: Tuple[float, float]) -> None:
        if len(control_points) != 4:
            raise ValueError("Для кубической кривой Безье требуется ровно 4 контрольные точки")
        
        Visualization.draw_control_polygon(img, control_points, x_range, y_range, (255, 0, 0))
        
        steps = BezierCurve.cubic_bezier_step(control_points, t)
        
        points_img = []
        for point in control_points:
            points_img.append(Visualization.map_to_image_coords(point, img.width, img.height, x_range, y_range))
        
        level1_img = []
        for point in steps['level1']:
            level1_img.append(Visualization.map_to_image_coords(point, img.width, img.height, x_range, y_range))
        
        level2_img = []
        for point in steps['level2']:
            level2_img.append(Visualization.map_to_image_coords(point, img.width, img.height, x_range, y_range))
        
        level3_img = []
        for point in steps['level3']:
            level3_img.append(Visualization.map_to_image_coords(point, img.width, img.height, x_range, y_range))
        
        for i in range(len(points_img) - 1):
            img.draw_line(points_img[i][0], points_img[i][1], points_img[i+1][0], points_img[i+1][1], (128, 128, 128))
        
        for i in range(len(level1_img) - 1):
            img.draw_line(level1_img[i][0], level1_img[i][1], level1_img[i+1][0], level1_img[i+1][1], (0, 128, 255))
        
        for i in range(len(level2_img) - 1):
            img.draw_line(level2_img[i][0], level2_img[i][1], level2_img[i+1][0], level2_img[i+1][1], (0, 255, 128))
        
        img.draw_point(level3_img[0][0], level3_img[0][1], (255, 255, 255), 3)
    
    @staticmethod
    def draw_bezier_surface(img: PPMImage, control_grid: List[List[Point3D]], u_steps: int = 20, v_steps: int = 20) -> None:
        if not control_grid or not control_grid[0]:
            raise ValueError("Сетка контрольных точек не может быть пустой")
        
        x_vals = [point[0] for row in control_grid for point in row]
        y_vals = [point[1] for row in control_grid for point in row]
        
        if not x_vals or not y_vals:
            raise ValueError("Сетка контрольных точек не содержит данных")
        
        x_range = (min(x_vals) - 1, max(x_vals) + 1)
        y_range = (min(y_vals) - 1, max(y_vals) + 1)
        
        for i in range(len(control_grid)):
            for j in range(len(control_grid[i])):
                p_img = Visualization.map_to_image_coords(
                    (control_grid[i][j][0], control_grid[i][j][1]), 
                    img.width, img.height, x_range, y_range
                )
                img.draw_point(p_img[0], p_img[1], (255, 255, 0), 1)
        
        for i in range(len(control_grid) - 1):
            for j in range(len(control_grid[i])):
                p1_img = Visualization.map_to_image_coords(
                    (control_grid[i][j][0], control_grid[i][j][1]), 
                    img.width, img.height, x_range, y_range
                )
                p2_img = Visualization.map_to_image_coords(
                    (control_grid[i+1][j][0], control_grid[i+1][j][1]), 
                    img.width, img.height, x_range, y_range
                )
                img.draw_line(p1_img[0], p1_img[1], p2_img[0], p2_img[1], (255, 0, 0))
        
        for i in range(len(control_grid)):
            for j in range(len(control_grid[i]) - 1):
                p1_img = Visualization.map_to_image_coords(
                    (control_grid[i][j][0], control_grid[i][j][1]), 
                    img.width, img.height, x_range, y_range
                )
                p2_img = Visualization.map_to_image_coords(
                    (control_grid[i][j+1][0], control_grid[i][j+1][1]), 
                    img.width, img.height, x_range, y_range
                )
                img.draw_line(p1_img[0], p1_img[1], p2_img[0], p2_img[1], (255, 0, 0))
        
        surface_points = BezierSurface.generate_surface_points(control_grid, u_steps, v_steps)
        
        for i in range(len(surface_points) - 1):
            for j in range(len(surface_points[i])):
                p1 = (surface_points[i][j][0], surface_points[i][j][1])
                p2 = (surface_points[i+1][j][0], surface_points[i+1][j][1])
                p1_img = Visualization.map_to_image_coords(p1, img.width, img.height, x_range, y_range)
                p2_img = Visualization.map_to_image_coords(p2, img.width, img.height, x_range, y_range)
                img.draw_line(p1_img[0], p1_img[1], p2_img[0], p2_img[1], (0, 255, 0))
        
        for i in range(len(surface_points)):
            for j in range(len(surface_points[i]) - 1):
                p1 = (surface_points[i][j][0], surface_points[i][j][1])
                p2 = (surface_points[i][j+1][0], surface_points[i][j+1][1])
                p1_img = Visualization.map_to_image_coords(p1, img.width, img.height, x_range, y_range)
                p2_img = Visualization.map_to_image_coords(p2, img.width, img.height, x_range, y_range)
                img.draw_line(p1_img[0], p1_img[1], p2_img[0], p2_img[1], (0, 255, 0))


def get_user_input_for_quadratic_bezier():
    print("=== Квадратичная кривая Безье ===")
    print("Введите 3 контрольные точки (формат: x y):")
    points = []
    for i in range(3):
        while True:
            try:
                coords = input(f"Точка {i} (x y): ").strip().split()
                if len(coords) != 2:
                    print("Пожалуйста, введите ровно два числа, разделенных пробелом")
                    continue
                x, y = float(coords[0]), float(coords[1])
                points.append((x, y))
                break
            except ValueError:
                print("Некорректный ввод. Пожалуйста, введите только числа")
    
    while True:
        try:
            t = float(input("Введите параметр t (0.0 - 1.0): "))
            if 0.0 <= t <= 1.0:
                break
            print("t должно быть в диапазоне от 0.0 до 1.0")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите число")
    
    while True:
        try:
            steps = int(input("Введите количество шагов для построения кривой (1-100): "))
            if 1 <= steps <= 100:
                break
            print("Количество шагов должно быть от 1 до 100")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите целое число")
    
    return points, t, steps


def get_user_input_for_cubic_bezier():
    print("=== Кубическая кривая Безье ===")
    print("Введите 4 контрольные точки (формат: x y):")
    points = []
    for i in range(4):
        while True:
            try:
                coords = input(f"Точка {i} (x y): ").strip().split()
                if len(coords) != 2:
                    print("Пожалуйста, введите ровно два числа, разделенных пробелом")
                    continue
                x, y = float(coords[0]), float(coords[1])
                points.append((x, y))
                break
            except ValueError:
                print("Некорректный ввод. Пожалуйста, введите только числа")
    
    while True:
        try:
            t = float(input("Введите параметр t (0.0 - 1.0): "))
            if 0.0 <= t <= 1.0:
                break
            print("t должно быть в диапазоне от 0.0 до 1.0")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите число")
    
    while True:
        try:
            steps = int(input("Введите количество шагов для построения кривой (1-100): "))
            if 1 <= steps <= 100:
                break
            print("Количество шагов должно быть от 1 до 100")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите целое число")
    
    return points, t, steps


def get_user_input_for_bezier_surface():
    print("=== Поверхность Безье ===")
    while True:
        try:
            rows = int(input("Введите количество строк в сетке контрольных точек (2-5): "))
            cols = int(input("Введите количество столбцов в сетке контрольных точек (2-5): "))
            if 2 <= rows <= 5 and 2 <= cols <= 5:
                break
            print("Количество строк и столбцов должно быть от 2 до 5")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите целые числа")
    
    grid = []
    print("Введите контрольные точки (формат: x y z):")
    for i in range(rows):
        row = []
        for j in range(cols):
            while True:
                try:
                    coords = input(f"Точка ({i},{j}) (x y z): ").strip().split()
                    if len(coords) != 3:
                        print("Пожалуйста, введите ровно три числа, разделенных пробелами")
                        continue
                    x, y, z = float(coords[0]), float(coords[1]), float(coords[2])
                    row.append((x, y, z))
                    break
                except ValueError:
                    print("Некорректный ввод. Пожалуйста, введите только числа")
        grid.append(row)
    
    while True:
        try:
            u_steps = int(input("Введите количество шагов для параметра u (5-30): "))
            v_steps = int(input("Введите количество шагов для параметра v (5-30): "))
            if 5 <= u_steps <= 30 and 5 <= v_steps <= 30:
                break
            print("Количество шагов должно быть от 5 до 30")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите целые числа")
    
    return grid, u_steps, v_steps


def create_quadratic_bezier_image(points, t, steps):
    x_vals = [p[0] for p in points]
    y_vals = [p[1] for p in points]
    x_range = (min(x_vals) - 1, max(x_vals) + 1)
    y_range = (min(y_vals) - 1, max(y_vals) + 1)
    
    img = PPMImage(500, 500)
    Visualization.draw_quadratic_bezier_step(img, points, t, x_range, y_range)
    img.save_ppm("квадратичная_безье_шаг.ppm")
    
    img = PPMImage(500, 500)
    Visualization.draw_control_polygon(img, points, x_range, y_range)
    Visualization.draw_bezier_curve(img, points, x_range, y_range, steps)
    img.save_ppm("квадратичная_безье_полн.ppm")
    
    print("Изображения квадратичной кривой Безье сохранены как:")
    print("- квадратичная_безье_шаг.ppm (поэтапное построение)")
    print("- квадратичная_безье_полн.ppm (полная кривая)")


def create_cubic_bezier_image(points, t, steps):
    x_vals = [p[0] for p in points]
    y_vals = [p[1] for p in points]
    x_range = (min(x_vals) - 1, max(x_vals) + 1)
    y_range = (min(y_vals) - 1, max(y_vals) + 1)
    
    img = PPMImage(500, 500)
    Visualization.draw_cubic_bezier_step(img, points, t, x_range, y_range)
    img.save_ppm("кубическая_безье_шаг.ppm")
    
    img = PPMImage(500, 500)
    Visualization.draw_control_polygon(img, points, x_range, y_range)
    Visualization.draw_bezier_curve(img, points, x_range, y_range, steps)
    img.save_ppm("кубическая_безье_полн.ppm")
    
    print("Изображения кубической кривой Безье сохранены как:")
    print("- кубическая_безье_шаг.ppm (поэтапное построение)")
    print("- кубическая_безье_полн.ppm (полная кривая)")


def create_bezier_surface_image(grid, u_steps, v_steps):
    img = PPMImage(600, 600)
    Visualization.draw_bezier_surface(img, grid, u_steps, v_steps)
    img.save_ppm("поверхность_безье.ppm")
    print("Изображение поверхности Безье сохранено как поверхность_безье.ppm")


def main_menu():
    print("Генератор кривых и поверхностей Безье")
    print("=====================================")
    print("1. Квадратичная кривая Безье")
    print("2. Кубическая кривая Безье") 
    print("3. Поверхность Безье")
    print("4. Выход")
    
    while True:
        try:
            choice = int(input("\nВыберите опцию (1-4): "))
            if 1 <= choice <= 4:
                return choice
            print("Пожалуйста, введите число от 1 до 4")
        except ValueError:
            print("Некорректный ввод. Пожалуйста, введите число")


def main():
    while True:
        choice = main_menu()
        
        if choice == 1:
            points, t, steps = get_user_input_for_quadratic_bezier()
            create_quadratic_bezier_image(points, t, steps)
        elif choice == 2:
            points, t, steps = get_user_input_for_cubic_bezier()
            create_cubic_bezier_image(points, t, steps)
        elif choice == 3:
            grid, u_steps, v_steps = get_user_input_for_bezier_surface()
            create_bezier_surface_image(grid, u_steps, v_steps)
        elif choice == 4:
            print("Выход из программы")
            break
        
        input("\nНажмите Enter для продолжения...")


if __name__ == "__main__":
    main()