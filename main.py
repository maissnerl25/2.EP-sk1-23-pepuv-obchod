import math
import random
from pathlib import Path

import pygame


WIDTH = 1100
HEIGHT = 720
FPS = 60

BG = (20, 32, 43)
PANEL = (34, 50, 62)
PANEL_LIGHT = (47, 66, 78)
CREAM = (246, 232, 198)
MUTED = (167, 183, 184)
ORANGE = (246, 154, 76)
YELLOW = (255, 213, 106)
GREEN = (111, 205, 143)
RED = (239, 106, 98)
BLUE = (117, 184, 222)
BOARD = (34, 102, 79)
COPPER = (211, 151, 92)
SOLDER_HOLD_SECONDS = 0.6
OVERHEAT_SECONDS = 1.3
DESOLDER_CHANCE = 0.3
ACCEPT_BUTTON = pygame.Rect(190, 450, 205, 58)
DECLINE_BUTTON = pygame.Rect(430, 450, 205, 58)
OFFER_NEXT_BUTTON = pygame.Rect(410, 418, 280, 58)
ROTATE_BUTTON = pygame.Rect(300, 606, 210, 46)
TOOL_BUTTON = pygame.Rect(530, 606, 240, 46)

#Kapesní rádio, Herní ovladač, Stolní lampička, Starý budík, Reproduktor, Dětská vysílačka
ORDERS = [
    ("Kapesní rádio", "Někdo ladil stanice až moc zhurta.", 4, 45, 50),
    ("Herní ovladač", "Tlačítko START už nechce startovat.", 5, 50, 65),
    ("Stolní lampička", "Kabel uvnitř občas zhasíná.", 3, 42, 45),
    ("Starý budík", "Ručičky stojí, ale čas běží dál.", 4, 46, 55),
    ("Reproduktor", "Hudba hraje jen při správném naklonění.", 5, 52, 70),
    ("Dětská vysílačka", "Ozývá se jenom šum a Josefovo kýchnutí.", 4, 46, 60),
]

ORDER_ITEM_FILES = {
    "Kapesní rádio": "radio.png",
    "Herní ovladač": "herni konzole.png",
    "Stolní lampička": "lampicka.png",
    "Starý budík": "budik.png",
    "Reproduktor": "reproduktor.png",
    "Dětská vysílačka": "detska vysilacka.png",
}

COMPONENT_FILES = {
    "brouk": "brouk.png",
    "dioda": "dioda.png",
    "kondenzátor": "kondenzator.png",
    "rezistor": "resistor.png",
}


def make_fonts():
    return {
        "title": pygame.font.SysFont("arial", 34, bold=True),
        "large": pygame.font.SysFont("arial", 29, bold=True),
        "medium": pygame.font.SysFont("arial", 21, bold=True),
        "normal": pygame.font.SysFont("arial", 17),
        "small": pygame.font.SysFont("arial", 14),
        "tiny": pygame.font.SysFont("arial", 12),
    }


def text(surface, value, font, color, position, center=False):
    image = font.render(value, True, color)
    rect = image.get_rect()
    if center:
        rect.center = position
    else:
        rect.topleft = position
    surface.blit(image, rect)
    return rect


def draw_button(surface, rect, label, font, active=True):
    color = ORANGE if active else PANEL_LIGHT
    pygame.draw.rect(surface, color, rect, border_radius=12)
    pygame.draw.rect(surface, (255, 220, 164) if active else MUTED, rect, 2, border_radius=12)
    text(surface, label, font, BG if active else MUTED, rect.center, center=True)


def remove_checker_background(image):
    width, height = image.get_size()
    pixels = pygame.image.tostring(image, "RGBA")
    candidate = bytearray(width * height)
    for index in range(width * height):
        offset = index * 4
        red, green, blue = pixels[offset:offset + 3]
        if min(red, green, blue) >= 110 and max(red, green, blue) - min(red, green, blue) <= 16:
            candidate[index] = 1

    background = bytearray(width * height)
    edge_pixels = []
    for x in range(width):
        edge_pixels.extend((x, (height - 1) * width + x))
    for y in range(1, height - 1):
        edge_pixels.extend((y * width, y * width + width - 1))

    while edge_pixels:
        index = edge_pixels.pop()
        if not candidate[index] or background[index]:
            continue
        background[index] = 1
        x = index % width
        y = index // width
        for neighbor_y in range(max(0, y - 1), min(height, y + 2)):
            row_start = neighbor_y * width
            for neighbor_x in range(max(0, x - 1), min(width, x + 2)):
                neighbor = row_start + neighbor_x
                if candidate[neighbor] and not background[neighbor]:
                    edge_pixels.append(neighbor)

    transparent_pixels = bytearray(pixels)
    for index, is_background in enumerate(background):
        if is_background:
            transparent_pixels[index * 4 + 3] = 0
    return pygame.image.fromstring(bytes(transparent_pixels), (width, height), "RGBA").convert_alpha()


def fit_image(image, size):
    scale = min(size[0] / image.get_width(), size[1] / image.get_height())
    dimensions = (max(1, round(image.get_width() * scale)),
                  max(1, round(image.get_height() * scale)))
    return pygame.transform.smoothscale(image, dimensions)


def load_assets():
    image_dir = Path(__file__).resolve().parent / "obrázky"
    background = pygame.image.load(str(image_dir / "pozadí.png")).convert()
    background = pygame.transform.scale(background, (WIDTH, HEIGHT))

    customer_dir = image_dir / "postavičky"
    customers = []
    for index in range(1, 6):
        image = pygame.image.load(str(customer_dir / f"postava{index}.png")).convert()
        image.set_colorkey(image.get_at((0, 0))[:3])
        customers.append(image)

    item_dir = image_dir / "věci"
    items = {}
    for order_name, filename in ORDER_ITEM_FILES.items():
        image = pygame.image.load(str(item_dir / filename)).convert()
        image = remove_checker_background(image)
        items[order_name] = {
            "offer": fit_image(image, (145, 125)),
            "workshop": fit_image(image, (160, 105)),
        }

    component_dir = image_dir / "součástky"
    components = {}
    for name, filename in COMPONENT_FILES.items():
        image = pygame.image.load(str(component_dir / filename)).convert_alpha()
        components[name] = fit_image(image, (76, 46))

    return {
        "background": background,
        "customers": customers,
        "large_customers": [
            pygame.transform.scale(image, (205, 286)) for image in customers
        ],
        "small_customers": [
            pygame.transform.scale(image, (92, 128)) for image in customers
        ],
        "items": items,
        "components": components,
    }


def new_order(exclude_name=None, exclude_character=None):
    available_orders = [order for order in ORDERS if order[0] != exclude_name]
    name, complaint, joints, seconds, reward = random.choice(available_orders or ORDERS)
    available_characters = [index for index in range(5) if index != exclude_character]
    character = random.choice(available_characters or list(range(5)))
    points = []
    for index in range(joints):
        angle = (math.tau * index / joints) - math.pi / 2
        radius_x = random.randint(130, 195)
        radius_y = random.randint(88, 125)
        points.append((520 + int(math.cos(angle) * radius_x),
                       405 + int(math.sin(angle) * radius_y)))
    component_sides = [
        "front" if index == 0 else "back" if index == 1
        else random.choice(("front", "back"))
        for index in range(len(points))
    ]
    desolder_points = (
        [random.randrange(len(points))]
        if random.random() < DESOLDER_CHANCE
        else []
    )
    return {
        "name": name,
        "complaint": complaint,
        "points": points,
        "seconds": seconds,
        "remaining": float(seconds),
        "reward": reward,
        "character": character,
        "components": [
            random.choice(tuple(COMPONENT_FILES))
            for _ in points
        ],
        "component_sides": component_sides,
        "sides": ["back" if side == "front" else "front" for side in component_sides],
        "desolder_points": desolder_points,
    }


def draw_header(surface, fonts, money, repaired):
    pygame.draw.rect(surface, (27, 43, 53), (0, 0, WIDTH, 85))
    pygame.draw.line(surface, (74, 91, 94), (0, 84), (WIDTH, 84), 2)
    text(surface, "JOSEFŮV OBCHOD", fonts["title"], CREAM, (34, 19))
    text(surface, "PÁJENÍ • OPRAVY • DOBRÁ NÁLADA", fonts["small"], MUTED, (38, 57))
    text(surface, f"Pokladna: {money} Kč", fonts["medium"], YELLOW, (770, 28))
    text(surface, f"Opraveno: {repaired}", fonts["normal"], GREEN, (950, 32))


def draw_shelf(surface):
    pygame.draw.rect(surface, (42, 54, 57), (0, 86, WIDTH, 90))
    pygame.draw.line(surface, (112, 93, 69), (0, 166), (WIDTH, 166), 8)
    for x, color, label in [
        (73, (209, 113, 70), "RADIO"),
        (205, (95, 155, 175), "HRAČKY"),
        (825, (197, 158, 84), "NÁŘADÍ"),
        (960, (107, 163, 119), "DÍLY"),
    ]:
        pygame.draw.rect(surface, color, (x, 108, 76, 48), border_radius=8)
        pygame.draw.rect(surface, (231, 211, 166), (x + 8, 116, 60, 25), 2, border_radius=4)
        text(surface, label, pygame.font.SysFont("arial", 9, bold=True), CREAM, (x + 38, 150), center=True)
    for x in range(0, WIDTH, 44):
        pygame.draw.circle(surface, (76, 84, 78), (x, 176), 2)


def board_point(point, side):
    if side == "back":
        return (point[0], 808 - point[1])
    return point


def find_action_point(
    order, position, board_side, soldered_points, removed_points, placed_points, tool
):
    closest_index = None
    closest_distance = 27
    for index, point in enumerate(order["points"]):
        if index in soldered_points:
            continue
        if index in order["desolder_points"] and index not in removed_points:
            required_tool = "desolder"
            required_side = order["sides"][index]
        elif index in removed_points and index not in placed_points:
            required_tool = "place"
            required_side = order["component_sides"][index]
        else:
            required_tool = "solder"
            required_side = order["sides"][index]
        if (
            required_side != board_side
            or tool != required_tool
        ):
            continue
        target = board_point(point, board_side)
        distance = math.hypot(position[0] - target[0], position[1] - target[1])
        if distance <= closest_distance:
            closest_index = index
            closest_distance = distance
    return closest_index


def draw_board(
    surface, fonts, order, soldered_points, removed_points, placed_points, tool,
    hold_time, wrong_flash, held_point_index, board_side, assets,
):
    board_rect = pygame.Rect(245, 204, 550, 385)
    pygame.draw.rect(surface, (14, 23, 31), board_rect.move(0, 7), border_radius=22)
    pygame.draw.rect(surface, PANEL, board_rect, border_radius=22)
    side_label = "PŘEDNÍ STRANA" if board_side == "front" else "ZADNÍ STRANA"
    text(surface, f"PRACOVNÍ STŮL • {side_label}", fonts["small"], MUTED, (265, 218))

    circuit = pygame.Rect(275, 253, 490, 303)
    pygame.draw.rect(surface, BOARD, circuit, border_radius=20)
    pygame.draw.rect(surface, (85, 155, 113), circuit, 3, border_radius=20)
    for x in range(circuit.left + 18, circuit.right, 25):
        for y in range(circuit.top + 16, circuit.bottom, 25):
            pygame.draw.circle(surface, (44, 119, 90), (x, y), 2)

    points = [board_point(point, board_side) for point in order["points"]]
    for index in range(len(points) - 1):
        pygame.draw.line(surface, COPPER, points[index], points[index + 1], 5)
    if len(points) > 2:
        pygame.draw.line(surface, COPPER, points[-1], points[0], 5)

    remaining_indices = [
        index for index in range(len(points))
        if index not in soldered_points
    ]
    for index, (point, component_name, component_side) in enumerate(zip(
        points, order["components"], order["component_sides"]
    )):
        if index in removed_points and index not in placed_points:
            continue
        if component_side != board_side:
            continue
        component = assets["components"][component_name]
        if board_side == "back":
            component = pygame.transform.flip(component, False, True)
        surface.blit(component, component.get_rect(center=point))

    for index, point in enumerate(points):
        done = index in soldered_points
        removal_pending = index in order["desolder_points"] and index not in removed_points
        placement_pending = index in removed_points and index not in placed_points
        if done and board_side != order["sides"][index]:
            continue
        if removal_pending:
            required_side = order["sides"][index]
            color = ORANGE
        elif placement_pending:
            required_side = order["component_sides"][index]
            color = BLUE
        else:
            required_side = order["sides"][index]
            color = GREEN if done else YELLOW
        if not done and board_side != required_side:
            continue
        if not done and not removal_pending and not placement_pending and tool != "solder":
            continue
        available = not done and (
            tool == "desolder" if removal_pending
            else tool == "place" if placement_pending
            else tool == "solder"
        )
        radius = 12 if done else 15
        if available or removal_pending or placement_pending:
            pygame.draw.circle(
                surface,
                color if removal_pending or placement_pending else (255, 235, 169),
                point,
                25,
                2,
            )
        pygame.draw.circle(surface, (22, 38, 39), point, radius + 3)
        pygame.draw.circle(surface, color, point, radius)
        pygame.draw.circle(surface, (255, 236, 190), point, 4)
        text(surface, str(index + 1), fonts["tiny"], BG, (point[0], point[1] - 25), center=True)
        if done:
            pygame.draw.circle(surface, (158, 171, 177), point, 9)
            pygame.draw.ellipse(surface, (216, 224, 222), (point[0] - 7, point[1] - 5, 14, 9))
            pygame.draw.circle(surface, GREEN, point, 20, 2)

    if held_point_index is not None and held_point_index < len(points):
        point = points[held_point_index]
        fill_ratio = min(1.0, hold_time / OVERHEAT_SECONDS)
        puddle_radius = 4 + round(25 * fill_ratio)
        pygame.draw.ellipse(
            surface,
            (132, 145, 151),
            (point[0] - puddle_radius, point[1] - puddle_radius // 2,
             puddle_radius * 2, puddle_radius),
        )
        pygame.draw.ellipse(
            surface,
            (220, 229, 228),
            (point[0] - puddle_radius // 2, point[1] - puddle_radius // 3,
             max(4, puddle_radius), max(3, puddle_radius // 2)),
        )
        pygame.draw.circle(surface, (245, 248, 238), (point[0] - 3, point[1] - 2), 2)

    if hold_time > 0:
        progress = min(1.0, hold_time / OVERHEAT_SECONDS)
        bar_color = GREEN if hold_time < SOLDER_HOLD_SECONDS else RED
        pygame.draw.rect(surface, (24, 35, 40), (390, 548, 260, 12), border_radius=6)
        pygame.draw.rect(surface, bar_color, (390, 548, int(260 * progress), 12), border_radius=6)
        text(surface, "Uvolni, než se součástka přehřeje!", fonts["tiny"], bar_color, (520, 568), center=True)
    elif wrong_flash > 0:
        instruction = "Zkontroluj správnou stranu a zvolený nástroj!"
        text(surface, instruction, fonts["small"], RED, (520, 574), center=True)
    elif remaining_indices:
        pending_removals = [
            index for index in remaining_indices
            if index in order["desolder_points"] and index not in removed_points
        ]
        pending_placements = [
            index for index in remaining_indices
            if index in removed_points and index not in placed_points
        ]
        pending_here = [
            index for index in pending_removals
            if order["sides"][index] == board_side
        ]
        placement_here = [
            index for index in pending_placements
            if order["component_sides"][index] == board_side
        ]
        available_solder_points = [
            index for index in remaining_indices
            if order["sides"][index] == board_side
            and index not in pending_removals
            and index not in pending_placements
        ]
        if pending_here:
            if tool == "desolder":
                instruction = f"Podrž bod {pending_here[0] + 1} a odpájej součástku"
            else:
                instruction = f"Přepni nástroj a odpájej bod {pending_here[0] + 1}"
        elif pending_removals:
            if tool == "solder" and available_solder_points:
                instruction = "Pájej zvýrazněné body, potom odpájej oranžový"
            elif tool == "desolder":
                required_label = "PŘEDNÍ" if order["sides"][pending_removals[0]] == "front" else "ZADNÍ"
                instruction = f"Otoč desku na {required_label} stranu k odpájení"
            elif tool == "solder":
                required_label = "PŘEDNÍ" if order["sides"][pending_removals[0]] == "front" else "ZADNÍ"
                instruction = f"Otoč desku na {required_label} stranu"
            else:
                instruction = "Přepni nástroj na odpájení"
        elif placement_here:
            if tool == "place":
                instruction = f"Podrž bod {placement_here[0] + 1} a přidej součástku"
            else:
                instruction = f"Přepni nástroj a přidej součástku {placement_here[0] + 1}"
        elif pending_placements:
            if tool == "place":
                required_label = "PŘEDNÍ" if order["component_sides"][pending_placements[0]] == "front" else "ZADNÍ"
                instruction = f"Otoč desku na {required_label} stranu pro součástku"
            elif tool == "solder" and available_solder_points:
                instruction = "Pájej body, potom vlož novou součástku"
            elif tool == "solder":
                required_label = "PŘEDNÍ" if order["component_sides"][pending_placements[0]] == "front" else "ZADNÍ"
                instruction = f"Otoč desku na {required_label} stranu pro součástku"
            else:
                instruction = "Přepni nástroj na přidání součástky"
        elif tool == "desolder":
            instruction = "Přepni nástroj zpět na pájení"
        elif tool == "place":
            instruction = "Přepni nástroj zpět na pájení"
        elif available_solder_points:
            instruction = "Pájej libovolný zvýrazněný bod"
        else:
            required_label = "PŘEDNÍ" if order["sides"][remaining_indices[0]] == "front" else "ZADNÍ"
            instruction = f"Otoč desku na {required_label} stranu"
        text(surface, instruction, fonts["small"], CREAM, (520, 574), center=True)
    else:
        text(surface, "Hotovo! Zakázka je opravená.", fonts["small"], GREEN, (520, 574), center=True)


def draw_solder_spill(surface):
    rng = random.Random(5813)
    for _ in range(34):
        x = rng.randint(8, WIDTH - 8)
        y = rng.randint(8, HEIGHT - 8)
        radius = rng.randint(9, 29)
        pygame.draw.circle(surface, (112, 124, 130), (x, y), radius)
        pygame.draw.ellipse(
            surface, (177, 188, 190),
            (x - radius // 2, y - radius // 2, radius, max(4, radius // 2)),
        )
        pygame.draw.circle(surface, (224, 230, 225), (x - radius // 4, y - radius // 4), max(2, radius // 7))
    for _ in range(55):
        x = rng.randint(4, WIDTH - 4)
        y = rng.randint(4, HEIGHT - 4)
        radius = rng.randint(2, 7)
        pygame.draw.circle(surface, (155, 169, 174), (x, y), radius)


def draw_customer(surface, fonts, order, soldered, money, repaired, message, remaining, assets):
    card = pygame.Rect(820, 204, 250, 385)
    pygame.draw.rect(surface, PANEL, card, border_radius=20)
    text(surface, "ZÁKAZNÍK", fonts["small"], MUTED, (842, 220))

    item = assets["items"][order["name"]]["workshop"]
    surface.blit(item, item.get_rect(center=(945, 307)))

    text(surface, order["name"], fonts["medium"], CREAM, (842, 378))
    text(surface, order["complaint"], fonts["tiny"], MUTED, (842, 407))
    text(surface, f"Odměna: {order['reward']} Kč", fonts["normal"], YELLOW, (842, 440))

    time_ratio = max(0, remaining / order["seconds"])
    pygame.draw.rect(surface, (24, 35, 40), (842, 476, 206, 12), border_radius=6)
    bar_color = GREEN if time_ratio > 0.45 else ORANGE if time_ratio > 0.2 else RED
    pygame.draw.rect(surface, bar_color, (842, 476, int(206 * time_ratio), 12), border_radius=6)
    text(surface, f"Čas: {max(0, math.ceil(remaining))} s", fonts["small"], CREAM, (842, 496))
    text(surface, f"Hotovo: {soldered}/{len(order['points'])}", fonts["small"], GREEN, (842, 521))
    if message:
        text(surface, message, fonts["tiny"], ORANGE, (842, 553))


def draw_shop_offer(surface, fonts, order, money, repaired, assets):
    surface.blit(assets["background"], (0, 0))
    text(surface, "JOSEFŮV OBCHOD", fonts["title"], CREAM, (34, 19))
    text(surface, f"Pokladna: {money} Kč", fonts["medium"], YELLOW, (770, 28))
    text(surface, f"Opraveno: {repaired}", fonts["normal"], GREEN, (950, 32))

    customer = assets["large_customers"][order["character"]]
    surface.blit(customer, customer.get_rect(midbottom=(950, 540)))

    panel = pygame.Surface((650, 320), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*PANEL, 235), panel.get_rect(), border_radius=22)
    pygame.draw.rect(panel, (*ORANGE, 255), panel.get_rect(), 3, border_radius=22)
    surface.blit(panel, (90, 215))
    text(surface, "ZÁKAZNÍK PŘIŠEL DO OBCHODU", fonts["small"], MUTED, (360, 253), center=True)
    text(surface, f"„Mohl bys mi opravit {order['name']}?“", fonts["large"], CREAM, (360, 307), center=True)
    text(surface, order["complaint"], fonts["normal"], MUTED, (360, 362), center=True)
    text(surface, f"Odměna za opravu: {order['reward']} Kč", fonts["medium"], YELLOW, (360, 410), center=True)
    item = assets["items"][order["name"]]["offer"]
    surface.blit(item, item.get_rect(center=(675, 365)))
    draw_button(surface, pygame.Rect(190, 450, 205, 58), "PŘIJMOUT", fonts["medium"])
    draw_button(surface, pygame.Rect(430, 450, 205, 58), "ODMÍTNOUT", fonts["medium"], active=False)
    text(surface, "Odmítni a přijde jiný zákazník.", fonts["small"], CREAM, (415, 515), center=True)


def draw_intro(surface, fonts, assets):
    surface.blit(assets["background"], (0, 0))
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((7, 14, 20, 90))
    surface.blit(shade, (0, 0))

    panel = pygame.Surface((600, 365), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*PANEL, 238), panel.get_rect(), border_radius=24)
    pygame.draw.rect(panel, (*ORANGE, 255), panel.get_rect(), 3, border_radius=24)
    surface.blit(panel, (250, 228))
    text(surface, "JOSEFŮV OBCHOD", fonts["title"], CREAM, (550, 289), center=True)
    text(surface, "Poctivé opravy, poctivé pájení!", fonts["medium"], YELLOW, (550, 335), center=True)
    text(surface, "Zákazníci nosí rádia, hračky i další rozbité věci.", fonts["normal"], CREAM, (550, 390), center=True)
    text(surface, "Podrž každý bod asi 0,6 s a uvolni před přehřátím!", fonts["normal"], CREAM, (550, 420), center=True)
    draw_button(surface, pygame.Rect(420, 475, 260, 62), "HRÁT", fonts["medium"])
    text(surface, "Klikni na HRÁT a otevři svou dílnu.", fonts["small"], MUTED, (550, 557), center=True)


def draw_result(surface, fonts, success, order, total_money, solder_overflow):
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((7, 14, 20, 190))
    surface.blit(shade, (0, 0))
    panel = pygame.Rect(300, 225, 500, 300)
    pygame.draw.rect(surface, PANEL, panel, border_radius=24)
    pygame.draw.rect(surface, GREEN if success else RED, panel, 3, border_radius=24)
    if success:
        text(surface, "PARÁDA, OPRAVENO!", fonts["large"], GREEN, (550, 282), center=True)
        text(surface, f"Zákazník zaplatil {order['reward']} Kč.", fonts["normal"], CREAM, (550, 333), center=True)
        text(surface, f"V pokladně máš {total_money} Kč.", fonts["normal"], YELLOW, (550, 363), center=True)
        button_label = "DALŠÍ ZÁKAZNÍK"
    else:
        if solder_overflow:
            text(surface, "CÍN PŘETEKL VŠUDE!", fonts["large"], RED, (550, 282), center=True)
            text(surface, "Příště uvolni tlačítko dřív, než se cín rozlije.", fonts["normal"], CREAM, (550, 342), center=True)
        else:
            text(surface, "ZÁKAZNÍK UŽ SPĚCHÁ...", fonts["large"], RED, (550, 282), center=True)
            text(surface, "Zakázka se nepovedla. Josef to zkusí znovu!", fonts["normal"], CREAM, (550, 342), center=True)
        button_label = "ZKUSIT ZNOVU"
    draw_button(surface, OFFER_NEXT_BUTTON, button_label, fonts["medium"])


def main():
    pygame.init()
    pygame.display.set_caption("JOSEFŮV OBCHOD — Pájecí dílna")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    fonts = make_fonts()
    assets = load_assets()
    pygame.mouse.set_visible(True)

    money = 0
    repaired = 0
    state = "intro"
    order = new_order()
    soldered_points = set()
    removed_points = set()
    placed_points = set()
    mouse_held = False
    held_point_index = None
    held_action = None
    hold_time = 0.0
    board_side = "front"
    tool = "solder"
    solder_overflow = False
    wrong_flash = 0.0
    message = ""
    message_time = 0.0
    running = True

    while running:
        dt = clock.tick(FPS) / 1000
        mouse_pos = pygame.mouse.get_pos()
        if state == "playing":
            order["remaining"] -= dt
            if order["remaining"] <= 0:
                state = "failed"
            elif held_point_index is not None:
                target = board_point(order["points"][held_point_index], board_side)
                distance = math.hypot(mouse_pos[0] - target[0], mouse_pos[1] - target[1])
                if not mouse_held or distance > 27:
                    held_point_index = None
                    hold_time = 0.0
                else:
                    hold_time += dt
                    if hold_time >= OVERHEAT_SECONDS:
                        state = "failed"
                        solder_overflow = True
                    elif hold_time >= SOLDER_HOLD_SECONDS:
                        if held_action == "desolder":
                            removed_points.add(held_point_index)
                        elif held_action == "place":
                            placed_points.add(held_point_index)
                        elif held_action == "solder":
                            soldered_points.add(held_point_index)
        wrong_flash = max(0.0, wrong_flash - dt)
        message_time = max(0.0, message_time - dt)
        if message_time == 0:
            message = ""

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == "playing" and ROTATE_BUTTON.collidepoint(event.pos):
                    board_side = "back" if board_side == "front" else "front"
                    mouse_held = False
                    held_point_index = None
                    held_action = None
                    hold_time = 0.0
                elif state == "playing" and TOOL_BUTTON.collidepoint(event.pos):
                    tool = {
                        "solder": "desolder",
                        "desolder": "place",
                        "place": "solder",
                    }[tool]
                    mouse_held = False
                    held_point_index = None
                    held_action = None
                    hold_time = 0.0
                elif state == "intro" and pygame.Rect(420, 475, 260, 62).collidepoint(event.pos):
                    state = "offer"
                elif state == "offer" and ACCEPT_BUTTON.collidepoint(event.pos):
                    order["remaining"] = float(order["seconds"])
                    board_side = "front"
                    tool = "solder"
                    soldered_points.clear()
                    removed_points.clear()
                    placed_points.clear()
                    state = "playing"
                elif state == "offer" and DECLINE_BUTTON.collidepoint(event.pos):
                    order = new_order(
                        exclude_name=order["name"],
                        exclude_character=order["character"],
                    )
                elif state in ("success", "failed") and OFFER_NEXT_BUTTON.collidepoint(event.pos):
                    order = new_order(
                        exclude_name=order["name"],
                        exclude_character=order["character"],
                    )
                    soldered_points.clear()
                    removed_points.clear()
                    placed_points.clear()
                    held_point_index = None
                    held_action = None
                    hold_time = 0.0
                    board_side = "front"
                    tool = "solder"
                    solder_overflow = False
                    wrong_flash = 0.0
                    if state == "success":
                        repaired += 1
                    state = "offer"
                elif state == "playing" and len(soldered_points) < len(order["points"]):
                    mouse_held = True
                    clicked_index = find_action_point(
                        order, event.pos, board_side, soldered_points,
                        removed_points, placed_points, tool,
                    )
                    if clicked_index is not None:
                        held_point_index = clicked_index
                        held_action = tool
                        hold_time = 0.0
                    else:
                        wrong_flash = 0.8
                        message = "Zkontroluj stranu desky a zvolený nástroj!"
                        message_time = 1.0
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                mouse_held = False
                held_point_index = None
                held_action = None
                hold_time = 0.0
                if state == "playing" and len(soldered_points) == len(order["points"]):
                    money += order["reward"]
                    state = "success"

        if state == "intro":
            draw_intro(screen, fonts, assets)
        elif state == "offer":
            draw_shop_offer(screen, fonts, order, money, repaired, assets)
        else:
            screen.blit(assets["background"], (0, 0))
            draw_header(screen, fonts, money, repaired)
            draw_board(
                screen, fonts, order, soldered_points, removed_points, placed_points,
                tool, hold_time, wrong_flash, held_point_index, board_side, assets,
            )
            if state == "playing":
                next_side = "ZADNÍ" if board_side == "front" else "PŘEDNÍ"
                draw_button(screen, ROTATE_BUTTON, f"OTOČIT NA {next_side}", fonts["small"])
                tool_labels = {
                    "solder": "NÁSTROJ: PÁJENÍ",
                    "desolder": "NÁSTROJ: ODPÁJENÍ",
                    "place": "NÁSTROJ: PŘIDAT SOUČÁSTKU",
                }
                tool_label = tool_labels[tool]
                draw_button(screen, TOOL_BUTTON, tool_label, fonts["small"])
            draw_customer(screen, fonts, order, len(soldered_points), money, repaired, message, order["remaining"], assets)
            text(screen, "LEVÉ TLAČÍTKO: PRÁCE S BODEM   •   TLAČÍTKA POD DESKOU: OTOČIT / ZMĚNIT NÁSTROJ   •   ESC: UKONČIT", fonts["small"], MUTED, (550, 665), center=True)

            if solder_overflow:
                draw_solder_spill(screen)
            if state in ("success", "failed"):
                draw_result(screen, fonts, state == "success", order, money, solder_overflow)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
