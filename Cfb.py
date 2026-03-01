#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════╗
║       GAME BOM ANALYZER - TERMUX TOOL        ║
║     Phân tích & Dự đoán số an toàn           ║
╚══════════════════════════════════════════════╝
"""

import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime

# ─── Màu sắc terminal ───────────────────────────────
class C:
    RED     = '\033[91m'
    GREEN   = '\033[92m'
    YELLOW  = '\033[93m'
    BLUE    = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN    = '\033[96m'
    WHITE   = '\033[97m'
    BOLD    = '\033[1m'
    DIM     = '\033[2m'
    RESET   = '\033[0m'

def clr(text, *colors):
    return ''.join(colors) + str(text) + C.RESET

# ─── Dữ liệu từ ảnh (seed data) ─────────────────────
SEED_DATA = [
    {"van": 7,  "result": "THUA",   "mo": [15],     "bom": [6, 2, 10, 3]},
    {"van": 8,  "result": "THẮNG",  "mo": [15, 7],  "bom": [3, 17, 19, 21]},
    {"van": 9,  "result": "THẮNG",  "mo": [15, 7],  "bom": [9, 12, 16, 20]},
    {"van": 10, "result": "THẮNG",  "mo": [15, 7],  "bom": [9, 11, 13, 4]},
    {"van": 11, "result": "THẮNG",  "mo": [15, 7],  "bom": [22, 6, 24, 23]},
    {"van": 12, "result": "THUA",   "mo": [],       "bom": [9, 8, 2, 15]},
    {"van": 13, "result": "THẮNG",  "mo": [7, 1],   "bom": [21, 9, 13, 2]},
    {"van": 14, "result": "THẮNG",  "mo": [7, 1],   "bom": [9, 6, 21, 22]},
    {"van": 15, "result": "THẮNG",  "mo": [7, 1],   "bom": [2, 20, 12, 17]},
    {"van": 16, "result": "THẮNG",  "mo": [7, 1],   "bom": [22, 18, 23, 15]},
    {"van": 17, "result": "THẮNG",  "mo": [7, 1],   "bom": [16, 18, 22, 6]},
    {"van": 18, "result": "THUA",   "mo": [],       "bom": [10, 18, 3, 7]},
    {"van": 19, "result": "THẮNG",  "mo": [1, 14],  "bom": [13, 11, 15, 9]},
    {"van": 20, "result": "THẮNG",  "mo": [1, 14],  "bom": [23, 13, 20, 19]},
    {"van": 21, "result": "THẮNG",  "mo": [1, 14],  "bom": [11, 23, 7, 19]},
    {"van": 22, "result": "THẮNG",  "mo": [1, 14],  "bom": [9, 4, 8, 16]},
    {"van": 23, "result": "THẮNG",  "mo": [1, 14],  "bom": [0, 12, 11, 5]},
    {"van": 24, "result": "THẮNG",  "mo": [1, 14],  "bom": [5, 11, 16, 24]},
    {"van": 25, "result": "THUA",   "mo": [1],      "bom": [15, 14, 23, 17]},
    {"van": 26, "result": "THẮNG",  "mo": [1, 21],  "bom": [10, 9, 11, 5]},
]

DATA_FILE  = os.path.expanduser("~/game_data.json")
LOG_FILE   = os.path.expanduser("~/game_log.txt")
MAX_NUMBER = 25   # Số từ 0 → 24

# ─── Lưu / Tải dữ liệu ──────────────────────────────
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            d = json.load(f)
    else:
        d = {
            "history": [],
            "balance": 52170.0,
            "initial_balance": 52170.0,
            "current_bet": 1670.0,
            "base_bet": 1670.0,
            "next_van": 27
        }
        d["history"] = SEED_DATA
        save_data(d)
    return d

def save_data(d):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

# ─── Parse log line ──────────────────────────────────
def parse_line(line):
    p = r'\[(\d+:\d+:\d+)\] Ván (\d+) \|.*?(THẮNG|THUA).*?Mở: \[([^\]]*)\].*?Bom: \[([^\]]*)\]'
    m = re.search(p, line)
    if m:
        t, van, res, mo_s, bom_s = m.groups()
        mo  = [int(x.strip()) for x in mo_s.split(',') if x.strip()]
        bom = [int(x.strip()) for x in bom_s.split(',') if x.strip()]
        return {"van": int(van), "result": res, "mo": mo, "bom": bom, "time": t}
    return None

# ─── Phân tích tần suất Bom ──────────────────────────
def analyze_bombs(history, last_n=None):
    data = history[-last_n:] if last_n else history
    bomb_cnt = Counter()
    safe_cnt = Counter()
    for g in data:
        for b in g['bom']:
            bomb_cnt[b] += 1
        if g['result'] == 'THẮNG':
            for m in g['mo']:
                safe_cnt[m] += 1
    return bomb_cnt, safe_cnt

# ─── Dự đoán số an toàn ─────────────────────────────
def predict_safe(history, n_pick=3):
    if len(history) < 3:
        return list(range(n_pick))

    bomb_cnt, _ = analyze_bombs(history)
    total = len(history)
    
    # Điểm nguy hiểm: trọng số cao hơn cho ván gần
    danger = defaultdict(float)
    for idx, g in enumerate(history):
        w = (idx + 1) / total
        for b in g['bom']:
            danger[b] += w

    # Số nào xuất hiện trong 3 ván Bom gần nhất
    hot_bombs = set()
    for g in history[-3:]:
        hot_bombs.update(g['bom'])

    # Chấm điểm: thấp = an toàn
    scores = {}
    for num in range(MAX_NUMBER):
        s = danger.get(num, 0)
        if num in hot_bombs:
            s += 2.0  # Phạt thêm nếu vừa là Bom
        scores[num] = s

    sorted_nums = sorted(scores, key=lambda x: scores[x])
    
    # Lọc bỏ số vừa mở ở ván trước
    last_mo = set(history[-1]['mo']) if history else set()
    candidates = [n for n in sorted_nums if n not in last_mo]
    
    return candidates[:n_pick]

# ─── Quản lý vốn: Martingale biến thể ───────────────
def calc_next_bet(d, result):
    base = d['base_bet']
    bal  = d['balance']
    
    # Đếm chuỗi thua gần nhất
    streak = 0
    for g in reversed(d['history']):
        if g['result'] == 'THUA':
            streak += 1
        else:
            break
    
    if result == 'THUA':
        # Sau mỗi lần thua, tăng x1.5 (không vượt 5% vốn)
        new_bet = min(d['current_bet'] * 1.5, bal * 0.05)
    else:
        # Thắng → về cược gốc
        new_bet = base
    
    return round(new_bet, 1), streak

# ─── Cảnh báo ────────────────────────────────────────
def check_alerts(d):
    alerts = []
    history = d['history']
    if not history:
        return alerts
    
    # Chuỗi thua liên tiếp
    lose_streak = 0
    for g in reversed(history):
        if g['result'] == 'THUA':
            lose_streak += 1
        else:
            break
    if lose_streak >= 2:
        alerts.append(('🚨 CẢNH BÁO', f'Đang thua {lose_streak} ván liên tiếp! Cân nhắc giảm cược.', C.RED))
    
    # Lợi nhuận âm
    profit = d['balance'] - d['initial_balance']
    if profit < 0 and abs(profit) > d['initial_balance'] * 0.1:
        alerts.append(('⚠️  VỐN', f'Đã mất {abs(profit):.1f} ({abs(profit)/d["initial_balance"]*100:.1f}% vốn gốc)', C.YELLOW))
    
    # Cược quá lớn
    if d['current_bet'] > d['balance'] * 0.08:
        alerts.append(('⚠️  CƯỢC', 'Mức cược đang quá cao so với vốn!', C.YELLOW))
    
    return alerts

# ─── Hiển thị Heatmap ────────────────────────────────
def print_heatmap(history):
    bomb_cnt, _ = analyze_bombs(history)
    max_v = max(bomb_cnt.values()) if bomb_cnt else 1
    hot_bombs = set()
    for g in history[-3:]:
        hot_bombs.update(g['bom'])

    print(clr('\n📊 HEATMAP SỐ BOM (0-24)', C.BOLD, C.CYAN))
    print(clr('  Đỏ đậm = hay là Bom | Xanh = an toàn | [*] = Bom 3 ván gần nhất', C.DIM))
    print()

    for row in range(5):
        line = '  '
        for col in range(5):
            num = row * 5 + col
            cnt = bomb_cnt.get(num, 0)
            ratio = cnt / max_v if max_v else 0
            
            mark = '[*]' if num in hot_bombs else f'[{num:2d}]'
            
            if ratio >= 0.75:
                color = C.RED + C.BOLD
            elif ratio >= 0.5:
                color = C.YELLOW
            elif ratio >= 0.25:
                color = C.GREEN
            else:
                color = C.CYAN

            line += clr(f'{mark}({cnt})', color) + '  '
        print(line)
    print()

# ─── Hiển thị Top số ─────────────────────────────────
def print_top_numbers(history):
    bomb_cnt, safe_cnt = analyze_bombs(history)
    
    print(clr('🔴 TOP 5 SỐ HAY LÀ BOM:', C.BOLD, C.RED))
    for num, cnt in bomb_cnt.most_common(5):
        bar = '█' * cnt
        print(f'   Số {num:2d}: {clr(bar, C.RED)} ({cnt} lần)')
    
    print()
    print(clr('🟢 TOP 5 SỐ AN TOÀN NHẤT (đã mở thành công):', C.BOLD, C.GREEN))
    for num, cnt in safe_cnt.most_common(5):
        bar = '█' * cnt
        print(f'   Số {num:2d}: {clr(bar, C.GREEN)} ({cnt} lần)')
    print()

# ─── Dashboard chính ─────────────────────────────────
def show_dashboard(d):
    os.system('clear')
    history = d['history']
    wins  = sum(1 for g in history if g['result'] == 'THẮNG')
    total = len(history)
    loses = total - wins
    wr    = wins / total * 100 if total else 0
    profit = d['balance'] - d['initial_balance']
    profit_color = C.GREEN if profit >= 0 else C.RED

    print(clr('╔══════════════════════════════════════════════╗', C.CYAN))
    print(clr('║       GAME BOM ANALYZER v1.0 - TERMUX        ║', C.CYAN, C.BOLD))
    print(clr('╚══════════════════════════════════════════════╝', C.CYAN))
    print()

    # ── Tài chính ──
    print(clr('💰 TÀI CHÍNH', C.BOLD, C.YELLOW))
    print(f'   Vốn gốc    : {clr(d["initial_balance"], C.WHITE)}')
    print(f'   Số dư       : {clr(d["balance"], C.GREEN if d["balance"] >= d["initial_balance"] else C.RED)}')
    print(f'   Lợi nhuận  : {clr(f"{profit:+.1f}", profit_color)}')
    print(f'   Cược hiện tại: {clr(d["current_bet"], C.YELLOW)}')
    print()

    # ── Thống kê ──
    print(clr('📈 THỐNG KÊ VÁN', C.BOLD, C.YELLOW))
    print(f'   Tổng ván    : {clr(total, C.WHITE)}')
    print(f'   Thắng       : {clr(wins, C.GREEN)}  |  Thua: {clr(loses, C.RED)}')
    wr_color = C.GREEN if wr >= 70 else (C.YELLOW if wr >= 50 else C.RED)
    print(f'   Tỷ lệ thắng : {clr(f"{wr:.2f}%", wr_color, C.BOLD)}')
    print()

    # ── Cảnh báo ──
    alerts = check_alerts(d)
    if alerts:
        for title, msg, color in alerts:
            print(clr(f'{title}: {msg}', color, C.BOLD))
        print()

    # ── Dự đoán ──
    predicted = predict_safe(history, n_pick=4)
    print(clr('🎯 DỰ ĐOÁN SỐ AN TOÀN VÁN TIẾP THEO:', C.BOLD, C.MAGENTA))
    pred_str = '  '.join([clr(f'[ {n} ]', C.GREEN, C.BOLD) for n in predicted])
    print(f'   {pred_str}')
    print(clr('   (Ưu tiên mở các số này)', C.DIM))
    print()

    # ── Lịch sử gần nhất ──
    print(clr('📜 5 VÁN GẦN NHẤT:', C.BOLD, C.YELLOW))
    for g in history[-5:]:
        icon = clr('●THẮNG', C.GREEN) if g['result'] == 'THẮNG' else clr('●THUA ', C.RED)
        print(f"   Ván {g['van']:3d} | {icon} | Mở:{g['mo']} | Bom:{g['bom']}")
    print()

# ─── Menu ────────────────────────────────────────────
def main_menu():
    print(clr('═' * 46, C.CYAN))
    print(clr('MENU:', C.BOLD))
    print('  1. Nhập kết quả ván mới')
    print('  2. Xem heatmap & top số')
    print('  3. Phân tích chi tiết')
    print('  4. Đặt lại vốn / cược gốc')
    print('  5. Import log từ file')
    print('  0. Thoát')
    print(clr('═' * 46, C.CYAN))
    return input(clr('Chọn: ', C.YELLOW)).strip()

# ─── Nhập ván mới ────────────────────────────────────
def input_new_game(d):
    print(clr('\n📝 NHẬP KẾT QUẢ VÁN MỚI', C.BOLD, C.CYAN))
    
    predicted = predict_safe(d['history'], n_pick=4)
    pred_str = '  '.join([str(n) for n in predicted])
    print(clr(f'  Gợi ý mở: {pred_str}', C.GREEN))
    print()

    # Kết quả
    while True:
        res = input('  Kết quả (t=Thắng / x=Thua): ').strip().lower()
        if res in ('t', 'x', 'thắng', 'thua', '1', '0'):
            result = 'THẮNG' if res in ('t', 'thắng', '1') else 'THUA'
            break
        print(clr('  Nhập t hoặc x!', C.RED))

    # Số đã mở
    mo_input = input('  Số đã MỞ (cách nhau bằng dấu phẩy, bỏ trống nếu không): ').strip()
    mo = [int(x.strip()) for x in mo_input.split(',') if x.strip().isdigit()]

    # Số Bom
    bom_input = input('  Số BOM (cách nhau bằng dấu phẩy): ').strip()
    bom = [int(x.strip()) for x in bom_input.split(',') if x.strip().isdigit()]

    # Cập nhật vốn
    bet = d['current_bet']
    if result == 'THẮNG':
        d['balance'] += bet
    else:
        d['balance'] -= bet

    # Tính cược tiếp theo
    next_bet, lose_streak = calc_next_bet(d, result)

    # Lưu ván
    van_num = d['next_van']
    game = {"van": van_num, "result": result, "mo": mo, "bom": bom,
            "time": datetime.now().strftime('%H:%M:%S')}
    d['history'].append(game)
    d['current_bet'] = next_bet
    d['next_van'] = van_num + 1
    save_data(d)

    # Log file
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        t = game['time']
        f.write(f"[{t}] Ván {van_num} | {result} | Mở: {mo} | Bom: {bom}\n")

    # Hiển thị kết quả
    print()
    res_clr = clr('✅ THẮNG!', C.GREEN, C.BOLD) if result == 'THẮNG' else clr('❌ THUA!', C.RED, C.BOLD)
    print(f'  {res_clr}')
    print(f'  Số dư mới   : {clr(d["balance"], C.YELLOW)}')
    print(f'  Cược tiếp   : {clr(next_bet, C.CYAN)}')
    
    # Cảnh báo thua liên tiếp
    if lose_streak >= 2:
        print(clr(f'\n  ⚠️  Thua {lose_streak} ván liên tiếp! Nghỉ ngơi hoặc giảm cược!', C.RED, C.BOLD))

    input(clr('\n  Nhấn Enter để tiếp tục...', C.DIM))

# ─── Phân tích chi tiết ──────────────────────────────
def detailed_analysis(d):
    os.system('clear')
    history = d['history']
    print(clr('📊 PHÂN TÍCH CHI TIẾT', C.BOLD, C.CYAN))
    print()

    print_heatmap(history)
    print_top_numbers(history)

    # Phân tích streak
    print(clr('📈 PHÂN TÍCH CHUỖI:', C.BOLD, C.YELLOW))
    max_win_streak = cur = 0
    max_lose_streak = cur_l = 0
    for g in history:
        if g['result'] == 'THẮNG':
            cur += 1; cur_l = 0
            max_win_streak = max(max_win_streak, cur)
        else:
            cur_l += 1; cur = 0
            max_lose_streak = max(max_lose_streak, cur_l)
    print(f'   Chuỗi thắng dài nhất : {clr(max_win_streak, C.GREEN)}')
    print(f'   Chuỗi thua dài nhất  : {clr(max_lose_streak, C.RED)}')

    # Tần suất số theo 10 ván gần nhất vs toàn bộ
    print()
    print(clr('🔢 SỐ XUẤT HIỆN LÀM BOM (10 VÁN GẦN NHẤT):', C.BOLD, C.YELLOW))
    bomb_recent, _ = analyze_bombs(history, last_n=10)
    for num, cnt in bomb_recent.most_common(8):
        bar = '█' * (cnt * 3)
        print(f'   Số {num:2d}: {clr(bar, C.RED)} {cnt}')

    print()
    input(clr('Nhấn Enter để quay lại...', C.DIM))

# ─── Import từ file log ──────────────────────────────
def import_from_log(d):
    path = input(clr('Đường dẫn file log: ', C.YELLOW)).strip()
    if not os.path.exists(path):
        print(clr('Không tìm thấy file!', C.RED))
        time.sleep(1)
        return

    existing_vans = {g['van'] for g in d['history']}
    added = 0
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            g = parse_line(line)
            if g and g['van'] not in existing_vans:
                d['history'].append(g)
                existing_vans.add(g['van'])
                added += 1

    d['history'].sort(key=lambda x: x['van'])
    d['next_van'] = max(g['van'] for g in d['history']) + 1
    save_data(d)
    print(clr(f'✅ Đã thêm {added} ván mới!', C.GREEN))
    time.sleep(1.5)

# ─── Đặt lại vốn ─────────────────────────────────────
def reset_settings(d):
    print(clr('\n⚙️  CÀI ĐẶT', C.BOLD, C.CYAN))
    bal = input(f'  Số dư hiện tại ({d["balance"]}): ').strip()
    if bal:
        d['balance'] = float(bal)
        d['initial_balance'] = float(bal)
    
    bet = input(f'  Cược gốc ({d["base_bet"]}): ').strip()
    if bet:
        d['base_bet'] = float(bet)
        d['current_bet'] = float(bet)
    
    save_data(d)
    print(clr('  ✅ Đã lưu!', C.GREEN))
    time.sleep(1)

# ─── MAIN ─────────────────────────────────────────────
def main():
    d = load_data()

    while True:
        show_dashboard(d)
        choice = main_menu()

        if choice == '1':
            input_new_game(d)
        elif choice == '2':
            os.system('clear')
            print_heatmap(d['history'])
            print_top_numbers(d['history'])
            input(clr('Nhấn Enter để quay lại...', C.DIM))
        elif choice == '3':
            detailed_analysis(d)
        elif choice == '4':
            reset_settings(d)
        elif choice == '5':
            import_from_log(d)
        elif choice == '0':
            print(clr('\nTạm biệt! Chúc bạn may mắn! 🍀\n', C.GREEN))
            break
        else:
            print(clr('Lựa chọn không hợp lệ!', C.RED))
            time.sleep(0.5)

if __name__ == '__main__':
    main()
