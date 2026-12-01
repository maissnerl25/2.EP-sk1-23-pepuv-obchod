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
BOARD = (34, 102, 79)
COPPER = (211, 151, 92)
SOLDER_HOLD_SECONDS = 0.6
OVERHEAT_SECONDS = 1.3
ACCEPT_BUTTON = pygame.Rect(190, 450, 205, 58)
DECLINE_BUTTON = pygame.Rect(430, 450, 205, 58)
OFFER_NEXT_BUTTON = pygame.Rect(410, 418, 280, 58)

#Kapesní rádio, Herní ovladač, Stolní lampička, Starý budík, Reproduktor, Dětská vysílačka
ORDERS = [
    ("Kapesní rádio", "Někdo ladil stanice až moc zhurta.", 4, 45, 50),
    ("Herní ovladač", "Tlačítko START už nechce startovat.", 5, 50, 65),
    ("Stolní lampička", "Kabel uvnitř občas zhasíná.", 3, 42, 45),
    ("Starý budík", "Ručičky stojí, ale čas běží dál.", 4, 46, 55),
    ("Reproduktor", "Hudba hraje jen při správném naklonění.", 5, 52, 70),
    ("Dětská vysílačka", "Ozývá se jenom šum a Josefovo kýchnutí.", 4, 46, 60),
]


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

    return {
        "background": background,
        "customers": customers,
        "large_customers": [
            pygame.transform.scale(image, (205, 286)) for image in customers
        ],
        "small_customers": [
            pygame.transform.scale(image, (92, 128)) for image in customers
        ],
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
    return {
        "name": name,
        "complaint": complaint,
        "points": points,
        "seconds": seconds,
        "remaining": float(seconds),
        "reward": reward,
        "character": character,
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


def draw_board(surface, fonts, order, soldered, hold_time, wrong_flash):
    board_rect = pygame.Rect(245, 204, 550, 385)
    pygame.draw.rect(surface, (14, 23, 31), board_rect.move(0, 7), border_radius=22)
    pygame.draw.rect(surface, PANEL, board_rect, border_radius=22)
    text(surface, "PRACOVNÍ STŮL", fonts["small"], MUTED, (265, 218))

    circuit = pygame.Rect(275, 253, 490, 303)
    pygame.draw.rect(surface, BOARD, circuit, border_radius=20)
    pygame.draw.rect(surface, (85, 155, 113), circuit, 3, border_radius=20)
    for x in range(circuit.left + 18, circuit.right, 25):
        for y in range(circuit.top + 16, circuit.bottom, 25):
            pygame.draw.circle(surface, (44, 119, 90), (x, y), 2)

    points = order["points"]
    for index in range(len(points) - 1):
        pygame.draw.line(surface, COPPER, points[index], points[index + 1], 5)
    if len(points) > 2:
        pygame.draw.line(surface, COPPER, points[-1], points[0], 5)

    pygame.draw.rect(surface, (55, 74, 86), (446, 347, 148, 112), border_radius=12)
    pygame.draw.rect(surface, (107, 128, 132), (446, 347, 148, 112), 2, border_radius=12)
    text(surface, "JOSEF", fonts["small"], CREAM, (520, 378), center=True)
    text(surface, "® 1987", fonts["tiny"], MUTED, (520, 403), center=True)
    pygame.draw.circle(surface, (ORANGE if wrong_flash > 0 else (81, 103, 101)), (520, 433), 8)

    for index, point in enumerate(points):
        done = index < soldered
        current = index == soldered
        color = GREEN if done else YELLOW if current else (105, 148, 123)
        radius = 15 if current else 12
        if current:
            pygame.draw.circle(surface, (255, 235, 169), point, 25, 2)
        pygame.draw.circle(surface, (22, 38, 39), point, radius + 3)
        pygame.draw.circle(surface, color, point, radius)
        pygame.draw.circle(surface, (255, 236, 190), point, 4)
        text(surface, str(index + 1), fonts["tiny"], BG, (point[0], point[1] - 25), center=True)
        if done:
            pygame.draw.circle(surface, GREEN, point, 20, 2)

    if hold_time > 0:
        progress = min(1.0, hold_time / OVERHEAT_SECONDS)
        bar_color = GREEN if hold_time < SOLDER_HOLD_SECONDS else RED
        pygame.draw.rect(surface, (24, 35, 40), (390, 548, 260, 12), border_radius=6)
        pygame.draw.rect(surface, bar_color, (390, 548, int(260 * progress), 12), border_radius=6)
        text(surface, "Uvolni, než se součástka přehřeje!", fonts["tiny"], bar_color, (520, 568), center=True)
    elif wrong_flash > 0:
        text(surface, "Zkus nejdřív další označený bod!", fonts["small"], RED, (520, 574), center=True)
    elif soldered < len(points):
        text(surface, f"Podrž levé tlačítko na bodu číslo {soldered + 1}", fonts["small"], CREAM, (520, 574), center=True)
    else:
        text(surface, "Hotovo! Zakázka je opravená.", fonts["small"], GREEN, (520, 574), center=True)


def draw_customer(surface, fonts, order, soldered, money, repaired, message, remaining, assets):
    card = pygame.Rect(820, 204, 250, 385)
    pygame.draw.rect(surface, PANEL, card, border_radius=20)
    text(surface, "ZÁKAZNÍK", fonts["small"], MUTED, (842, 220))

    customer = assets["small_customers"][order["character"]]
    surface.blit(customer, customer.get_rect(center=(945, 307)))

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
    text(surface, "ZÁKAZNÍK PŘIŠEL DO OBCHODU", fonts["small"], MUTED, (415, 253), center=True)
    text(surface, f"„Mohl bys mi opravit {order['name']}?“", fonts["large"], CREAM, (415, 307), center=True)
    text(surface, order["complaint"], fonts["normal"], MUTED, (415, 362), center=True)
    text(surface, f"Odměna za opravu: {order['reward']} Kč", fonts["medium"], YELLOW, (415, 410), center=True)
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


def draw_result(surface, fonts, success, order, total_money):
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
    soldered = 0
    mouse_held = False
    held_point_index = None
    hold_time = 0.0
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
                target = order["points"][held_point_index]
                distance = math.hypot(mouse_pos[0] - target[0], mouse_pos[1] - target[1])
                if not mouse_held or distance > 27:
                    held_point_index = None
                    hold_time = 0.0
                else:
                    hold_time += dt
                    if hold_time >= OVERHEAT_SECONDS:
                        state = "failed"
                    elif hold_time >= SOLDER_HOLD_SECONDS and held_point_index == soldered:
                        soldered += 1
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
                mouse_held = True
                if state == "intro" and pygame.Rect(420, 475, 260, 62).collidepoint(event.pos):
                    state = "offer"
                elif state == "offer" and ACCEPT_BUTTON.collidepoint(event.pos):
                    order["remaining"] = float(order["seconds"])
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
                    soldered = 0
                    held_point_index = None
                    hold_time = 0.0
                    wrong_flash = 0.0
                    if state == "success":
                        repaired += 1
                    state = "offer"
                elif state == "playing" and soldered < len(order["points"]):
                    target = order["points"][soldered]
                    distance = math.hypot(event.pos[0] - target[0], event.pos[1] - target[1])
                    if distance <= 27:
                        held_point_index = soldered
                        hold_time = 0.0
                    else:
                        wrong_flash = 0.8
                        message = "Pozor na součástky!"
                        message_time = 1.0
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                mouse_held = False
                held_point_index = None
                hold_time = 0.0
                if state == "playing" and soldered == len(order["points"]):
                    money += order["reward"]
                    state = "success"

        if state == "intro":
            draw_intro(screen, fonts, assets)
        elif state == "offer":
            draw_shop_offer(screen, fonts, order, money, repaired, assets)
        else:
            screen.blit(assets["background"], (0, 0))
            draw_header(screen, fonts, money, repaired)
            draw_board(screen, fonts, order, soldered, hold_time, wrong_flash)
            draw_customer(screen, fonts, order, soldered, money, repaired, message, order["remaining"], assets)
            text(screen, "LEVÉ TLAČÍTKO: PÁJET   •   ESC: UKONČIT", fonts["small"], MUTED, (550, 665), center=True)

            if state in ("success", "failed"):
                draw_result(screen, fonts, state == "success", order, money)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
