# =====================================================================
# SHARED LIVING CHORE & EXPENSE OPTIMIZER
# Computational Thinking and Programming (2026CSAE100) - Mini Project
# Bennett University, School of CSET
#
# Team Members & Contribution:
#   Bhavya    - Team lead: data model (classes), CSV storage, expense
#               entry + split decision tree, main menu
#   Ayati     - Balance calculation, debt optimizer, sorting comparison
#   Dhwanika  - Chore scheduler, chore decision tree, data dashboard
#   Arpit     - Roommate management, equal-split helper
#   Chaitanya - Text bar-chart helper, demo data loader
#
# ---------------------------------------------------------------------
# [EL Activity 3: Problem Decomposition Workshop]
# Real-world problem: roommates fight over who paid what and whose turn
# it is to clean. We broke it into 5 sub-problems -> modules -> functions:
#   1. Store household data      -> Roommate/Expense/Chore classes,
#                                   read_csv(), write_csv(), load/save_data()
#   2. Record & split expenses   -> add_expense(), split_decision_tree(),
#                                   equal_split()
#   3. Settle who owes whom      -> get_balances(), optimize_debts(),
#                                   settle_debts()
#   4. Fair chore rotation       -> schedule_chores(), update_chore()
#   5. Understand the data       -> sort_expenses(), show_dashboard(),
#                                   bar_chart()
# Each function does ONE job so it can be written and tested on its own
# by one team member.
#
# [EL Activity 4: Card Sorting Activity]
# We wrote every input, process and output on cards and sorted them into
# the groups that became the sections of this file:
#   Inputs    : roommate name, amount, payer, category, y/n answers
#   Processes : split rules, balance math, chore rotation, sorting
#   Storage   : roommates.csv, expenses.csv, chores.csv
#   Outputs   : settlement list, chore table, dashboard charts
# Alternative algorithms compared (see Ayati's section):
#   - Bubble Sort vs Insertion Sort (comparisons & swaps counted live)
#   - Paying every raw due one by one vs Greedy debt optimizer
# =====================================================================

import csv
from datetime import datetime

ROOMMATES_FILE = "roommates.csv"
EXPENSES_FILE = "expenses.csv"
CHORES_FILE = "chores.csv"

ROOMMATE_HEADERS = ["Name", "Score", "Available"]
EXPENSE_HEADERS = ["Date", "Description", "Category", "Payer", "Amount", "Shares"]
CHORE_HEADERS = ["Date", "Chore", "Assigned_To", "Status", "Note"]

CATEGORIES = ("Groceries", "Utilities", "Food & Dining", "Household Supplies", "Miscellaneous")
CHORES = ("Kitchen Cleaning", "Washing Dishes", "Trash Disposal", "Grocery Run", "Floor Sweeping")


# =====================================================================
# SECTION 1: DATA MODEL - Written by Bhavya
# [EL Activity 6: Object Modeling with Paper Cards]
# Entities identified: Roommate, Expense, Chore, Household.
#   - Encapsulation : each class keeps its own data together with the
#                     method that converts it to a CSV row (to_row).
#   - Inheritance   : Expense and Chore both inherit from Record, since
#                     both are dated entries saved as one CSV row.
#   - Composition   : a Household HAS many roommates, expenses, chores.
# =====================================================================

class Roommate:
    def __init__(self, name, score=0, available=True):
        self.name = name
        self.score = int(score)
        self.available = available

    def to_row(self):
        return [self.name, str(self.score), "Yes" if self.available else "No"]


class Record:
    """Parent class for any dated entry stored in a CSV file."""
    def __init__(self, date):
        self.date = date

    def to_row(self):
        raise NotImplementedError("Child classes must define to_row()")


class Expense(Record):
    def __init__(self, date, desc, category, payer, amount, shares):
        super().__init__(date)
        self.desc = desc
        self.category = category
        self.payer = payer
        self.amount = float(amount)
        self.shares = shares  # {roommate_name: amount_owed}

    def to_row(self):
        shares_text = "|".join(f"{n}:{v:.2f}" for n, v in self.shares.items())
        return [self.date, self.desc, self.category, self.payer, f"{self.amount:.2f}", shares_text]


class Chore(Record):
    def __init__(self, date, chore_name, assigned_to, status="Pending", note="Scheduled"):
        super().__init__(date)
        self.chore_name = chore_name
        self.assigned_to = assigned_to
        self.status = status
        self.note = note

    def to_row(self):
        return [self.date, self.chore_name, self.assigned_to, self.status, self.note]


class Household:
    def __init__(self):
        self.roommates = []
        self.expenses = []
        self.chores = []

    def find_roommate(self, name):
        for r in self.roommates:
            if r.name.lower() == name.lower():
                return r
        return None

    def available_roommates(self):
        return [r for r in self.roommates if r.available]


# =====================================================================
# SECTION 2: FILE STORAGE (CSV) - Written by Bhavya
# =====================================================================

def read_csv(filename, headers):
    """Return all data rows (header skipped). Creates the file if missing."""
    try:
        with open(filename, newline="") as f:
            rows = [row for row in csv.reader(f) if row]
        return rows[1:]
    except FileNotFoundError:
        write_csv(filename, headers, [])
        return []


def write_csv(filename, headers, rows):
    with open(filename, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def load_data():
    house = Household()
    for row in read_csv(ROOMMATES_FILE, ROOMMATE_HEADERS):
        if len(row) >= 3:
            house.roommates.append(Roommate(row[0], int(row[1]), row[2] == "Yes"))

    for row in read_csv(EXPENSES_FILE, EXPENSE_HEADERS):
        if len(row) >= 6:
            shares = {}
            for item in row[5].split("|"):
                if ":" in item:
                    name, val = item.split(":", 1)
                    shares[name] = float(val)
            house.expenses.append(Expense(row[0], row[1], row[2], row[3], float(row[4]), shares))

    for row in read_csv(CHORES_FILE, CHORE_HEADERS):
        if len(row) >= 5:
            house.chores.append(Chore(*row[:5]))
    return house


def save_data(house):
    write_csv(ROOMMATES_FILE, ROOMMATE_HEADERS, [r.to_row() for r in house.roommates])
    write_csv(EXPENSES_FILE, EXPENSE_HEADERS, [e.to_row() for e in house.expenses])
    write_csv(CHORES_FILE, CHORE_HEADERS, [c.to_row() for c in house.chores])


def pick_number(prompt, options):
    """Show a numbered list and return the chosen item, or None if invalid."""
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt}")
    try:
        num = int(input(prompt))
        if 1 <= num <= len(options):
            return options[num - 1]
    except ValueError:
        pass
    print("Invalid choice.")
    return None


# =====================================================================
# SECTION 3: ROOMMATE MANAGEMENT - Written by Arpit
# =====================================================================

def equal_split(names, amount):
    """Split equally; the last person absorbs the rounding paisa."""
    each = round(amount / len(names), 2)
    shares = {name: each for name in names[:-1]}
    shares[names[-1]] = round(amount - each * (len(names) - 1), 2)
    return shares


def manage_roommates(house):
    print("\nRoommates:")
    if not house.roommates:
        print("  None added yet.")
    for i, r in enumerate(house.roommates, 1):
        print(f"  {i}. {r.name} (Score: {r.score:+d}, {'Available' if r.available else 'Away'})")

    act = input("\n[A] Add Roommate | [T] Toggle Availability | [Enter] Back: ").strip().lower()
    if act == "a":
        name = input("Name: ").strip()
        if name == "" or any(ch in name for ch in ",|:"):
            print("Invalid name.")
        elif house.find_roommate(name):
            print("Already exists.")
        else:
            house.roommates.append(Roommate(name))
            save_data(house)
            print(f"Added {name}.")
    elif act == "t" and house.roommates:
        try:
            idx = int(input("Roommate number: ")) - 1
            if 0 <= idx < len(house.roommates):
                house.roommates[idx].available = not house.roommates[idx].available
                save_data(house)
                print("Availability updated.")
            else:
                print("Invalid number.")
        except ValueError:
            print("Invalid input.")


# =====================================================================
# SECTION 4: EXPENSE ENTRY - Written by Bhavya
# [EL Activity 5: Decision Tree Design]
# Expense split decision tree (nested if/else):
#   Q1 Essential?  -- yes --> Q2 All present? -- yes --> Equal split (all)
#                  |                          \-- no  --> Equal split (available)
#                  \- no  --> Q2 Equal usage? -- yes --> Equal split (selected)
#                                             \-- no  --> Custom amounts
# =====================================================================

def split_decision_tree(house, amount):
    print("\n--- Expense Split Decision Tree ---")
    q1 = input("Q1. Shared household essential (Rent/Wi-Fi/Utilities/Groceries)? (y/n): ").strip().lower()

    if q1 == "y":
        q2 = input("Q2. Were all roommates present? (y/n): ").strip().lower()
        if q2 == "y":
            names = [r.name for r in house.roommates]
            return equal_split(names, amount), "Essential -> All Present -> Equal Split (All)"
        avail = house.available_roommates() or house.roommates
        names = [r.name for r in avail]
        return equal_split(names, amount), "Essential -> Some Away -> Equal Split (Available Only)"

    q2 = input("Q2. Equal usage among participants? (y/n): ").strip().lower()
    for i, r in enumerate(house.roommates, 1):
        print(f"  {i}. {r.name}")

    selected = []
    try:
        for part in input("Enter roommate numbers (e.g. 1, 2, 4): ").split(","):
            num = int(part.strip())
            if not 1 <= num <= len(house.roommates):
                print("Invalid roommate number.")
                return None, ""
            name = house.roommates[num - 1].name
            if name not in selected:
                selected.append(name)
    except ValueError:
        print("Invalid input.")
        return None, ""

    if q2 == "y":
        return equal_split(selected, amount), "Non-Essential -> Equal Usage -> Equal Split (Selected)"

    # Unequal usage: ask each person's share, last person pays the rest
    shares = {}
    left = amount
    for name in selected[:-1]:
        try:
            val = float(input(f"  Share for {name} (Remaining Rs. {left:.2f}): "))
        except ValueError:
            print("Invalid number.")
            return None, ""
        if val < 0 or val > left + 0.01:
            print("Invalid share amount.")
            return None, ""
        shares[name] = round(val, 2)
        left = round(left - val, 2)
    shares[selected[-1]] = round(left, 2)
    print(f"  Remaining share for {selected[-1]}: Rs. {left:.2f}")
    return shares, "Non-Essential -> Unequal Usage -> Custom Split"


def add_expense(house):
    if len(house.roommates) < 2:
        print("Add at least 2 roommates first.")
        return

    desc = input("Description: ").strip()
    if desc == "":
        print("Description cannot be empty.")
        return

    print("\nCategory:")
    category = pick_number("Choose category: ", CATEGORIES)
    if category is None:
        return

    print("\nWho paid?")
    payer = pick_number("Choose payer: ", [r.name for r in house.roommates])
    if payer is None:
        return

    try:
        amount = float(input("Amount (Rs.): "))
    except ValueError:
        print("Invalid amount.")
        return
    if amount <= 0:
        print("Amount must be greater than 0.")
        return

    shares, path = split_decision_tree(house, amount)
    if shares is None:
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    house.expenses.append(Expense(now, desc, category, payer, amount, shares))
    save_data(house)
    print(f"\nDecision Path: {path}")
    print(f"Saved: {desc} (Rs. {amount:.2f}) paid by {payer}.")


# =====================================================================
# SECTION 5: BALANCES & DEBT OPTIMIZER - Written by Ayati
# [EL Activity 4: Card Sorting - comparing algorithmic approaches]
# Naive approach: every person pays back every expense separately
#   (counted as raw_dues). Greedy approach: net each person's balance,
#   then repeatedly match the biggest debtor with the biggest creditor.
#   This needs at most (n - 1) payments for n roommates.
# =====================================================================

def get_balances(house):
    """Return (paid, share, balance, raw_dues). Balance > 0 means gets back."""
    paid = {r.name: 0.0 for r in house.roommates}
    share = {r.name: 0.0 for r in house.roommates}
    raw_dues = 0

    for exp in house.expenses:
        for person in [exp.payer] + list(exp.shares):
            paid.setdefault(person, 0.0)
            share.setdefault(person, 0.0)
        paid[exp.payer] += exp.amount
        for person, amt in exp.shares.items():
            share[person] += amt
            if person != exp.payer and amt > 0:
                raw_dues += 1

    balances = {name: round(paid[name] - share[name], 2) for name in paid}
    return paid, share, balances, raw_dues


def optimize_debts(balances):
    """Greedy settlement: biggest debtor pays biggest creditor each round."""
    debtors = {n: -b for n, b in balances.items() if b < -0.01}
    creditors = {n: b for n, b in balances.items() if b > 0.01}
    txns = []

    while debtors and creditors:
        d = max(debtors, key=debtors.get)
        c = max(creditors, key=creditors.get)
        amt = min(debtors[d], creditors[c])
        txns.append((d, c, round(amt, 2)))
        debtors[d] -= amt
        creditors[c] -= amt
        if debtors[d] < 0.01:
            del debtors[d]
        if creditors[c] < 0.01:
            del creditors[c]
    return txns


def settle_debts(house):
    paid, share, balances, raw_dues = get_balances(house)
    if not balances:
        print("No financial records yet.")
        return

    print(f"\n{'Roommate':<12} {'Paid':>10} {'Share':>10} {'Balance':>11}  Status")
    print("-" * 55)
    for name, bal in balances.items():
        status = "Gets Back" if bal > 0.01 else "Owes" if bal < -0.01 else "Settled"
        print(f"{name:<12} {paid[name]:>10.2f} {share[name]:>10.2f} {bal:>+11.2f}  {status}")

    txns = optimize_debts(balances)
    print("\nOptimized Paybacks:")
    if not txns:
        print("All balances are settled.")
        return
    print(f"Reduced from {raw_dues} raw dues to {len(txns)} transaction(s):")
    for i, (debtor, creditor, amt) in enumerate(txns, 1):
        print(f"  {i}. {debtor} -> Rs. {amt:.2f} -> {creditor}")


# =====================================================================
# SECTION 6: SORTING COMPARISON - Written by Ayati
# [EL Activity 4: Card Sorting - comparing algorithmic approaches]
# Bubble Sort and Insertion Sort run on the same data and we count
# comparisons and swaps/shifts, so the user can see which does less work.
# Both are O(n^2) in the worst case, but Insertion Sort usually does
# fewer comparisons on nearly-sorted data (e.g. expenses sorted by date).
# =====================================================================

def sort_key(exp, field):
    if field == "amount":
        return exp.amount
    if field == "category":
        return exp.category.lower()
    return exp.date


def bubble_sort(data, field):
    arr = list(data)
    comp = swaps = 0
    n = len(arr)
    for i in range(n):
        changed = False
        for j in range(n - i - 1):
            comp += 1
            if sort_key(arr[j], field) > sort_key(arr[j + 1], field):
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swaps += 1
                changed = True
        if not changed:  # already sorted -> stop early
            break
    return arr, comp, swaps


def insertion_sort(data, field):
    arr = list(data)
    comp = shifts = 0
    for i in range(1, len(arr)):
        cur = arr[i]
        cur_val = sort_key(cur, field)
        j = i - 1
        while j >= 0:
            comp += 1
            if sort_key(arr[j], field) <= cur_val:
                break
            arr[j + 1] = arr[j]
            shifts += 1
            j -= 1
        arr[j + 1] = cur
    return arr, comp, shifts


def sort_expenses(house):
    if not house.expenses:
        print("No expenses to sort.")
        return

    print("Sort expenses by:")
    field = pick_number("Choose (1-3): ", ["Amount", "Category", "Date"])
    if field is None:
        return
    field = field.lower()

    _, b_comp, b_swaps = bubble_sort(house.expenses, field)
    i_arr, i_comp, i_shifts = insertion_sort(house.expenses, field)

    print(f"\nSorting Strategy Comparison ({len(house.expenses)} records by {field}):")
    print(f"{'Algorithm':<18} {'Comparisons':>12} {'Swaps/Shifts':>14}")
    print("-" * 46)
    print(f"{'Bubble Sort':<18} {b_comp:>12} {b_swaps:>14}")
    print(f"{'Insertion Sort':<18} {i_comp:>12} {i_shifts:>14}")

    print(f"\n{'Date':<17} {'Category':<19} {'Description':<18} {'Payer':<10} {'Amount':>8}")
    print("-" * 76)
    for exp in i_arr:
        print(f"{exp.date:<17} {exp.category:<19} {exp.desc[:17]:<18} {exp.payer:<10} {exp.amount:>8.2f}")


# =====================================================================
# SECTION 7: CHORE SCHEDULER - Written by Dhwanika
# Rotation rule: for each chore, give it to the available roommate who
# did THIS chore least recently; on a tie, pick the one with fewer total
# chores. Nobody gets two chores on the same day unless everyone has one.
# =====================================================================

def schedule_chores(house):
    avail = house.available_roommates()
    if not avail:
        print("No available roommates.")
        return

    today = datetime.now().strftime("%Y-%m-%d")
    counts = {r.name: 0 for r in avail}
    last_done = {}  # (chore, person) -> index of last time they did it
    for i, c in enumerate(house.chores):
        if c.assigned_to in counts:
            counts[c.assigned_to] += 1
            last_done[(c.chore_name, c.assigned_to)] = i

    used_today = []
    added = []
    for chore in CHORES:
        pool = [r.name for r in avail if r.name not in used_today] or [r.name for r in avail]
        best = min(pool, key=lambda name: (last_done.get((chore, name), -1), counts[name]))

        task = Chore(today, chore, best)
        house.chores.append(task)
        added.append(task)
        used_today.append(best)
        counts[best] += 1
        last_done[(chore, best)] = len(house.chores)

    save_data(house)
    print(f"\nChore Schedule for {today}:")
    print(f"{'Chore':<18} {'Assigned To':<14} Status")
    print("-" * 42)
    for t in added:
        print(f"{t.chore_name:<18} {t.assigned_to:<14} {t.status}")


# =====================================================================
# SECTION 8: CHORE STATUS UPDATE - Written by Dhwanika
# [EL Activity 5: Decision Tree Design]
# Chore accountability decision tree (nested if/else):
#   Q1 Completed? -- yes --> Completed, score +1
#                 \- no  --> Q2 Valid excuse? -- yes --> Swap to least-loaded
#                                             |          roommate, no penalty
#                                             \-- no --> Score already < 0?
#                                                        yes -> Repeat miss, -2
#                                                        no  -> First warning, -1
# =====================================================================

def update_chore(house):
    if not house.chores:
        print("No chores logged yet.")
        return

    print(f"\n{'ID':<4} {'Date':<12} {'Chore':<18} {'Assigned To':<12} {'Status':<10} Note")
    print("-" * 74)
    for i, c in enumerate(house.chores, 1):
        print(f"{i:<4} {c.date:<12} {c.chore_name:<18} {c.assigned_to:<12} {c.status:<10} {c.note}")

    choice = input("\nEnter Chore ID to update (Enter to skip): ").strip()
    if choice == "":
        return
    if not choice.isdigit() or not 1 <= int(choice) <= len(house.chores):
        print("Invalid ID.")
        return

    task = house.chores[int(choice) - 1]
    if task.status == "Completed":
        print("Already completed.")
        return

    person = house.find_roommate(task.assigned_to)
    print(f"\n--- Chore Decision Tree ({task.chore_name} - {task.assigned_to}) ---")

    if input("Q1. Was the chore completed? (y/n): ").strip().lower() == "y":
        task.status, task.note = "Completed", "Done on time"
        if person:
            person.score += 1
        print("Decision: Completed (+1 score)")

    elif input("Q2. Valid excuse (Sick/Exam/Away)? (y/n): ").strip().lower() == "y":
        candidates = [r.name for r in house.available_roommates()
                      if r.name.lower() != task.assigned_to.lower()]
        if not candidates:
            print("No other available roommate to swap with.")
            return
        load = {name: 0 for name in candidates}
        for c in house.chores:
            if c.assigned_to in load:
                load[c.assigned_to] += 1
        backup = min(candidates, key=load.get)
        task.note = f"Swapped from {task.assigned_to}"
        task.assigned_to = backup
        print(f"Decision: Valid Excuse -> Swapped to {backup} (No penalty)")

    elif person and person.score < 0:
        task.status, task.note = "Overdue", "Repeat miss"
        person.score -= 2
        print("Decision: Repeat Miss -> Overdue (-2 score)")

    else:
        task.status, task.note = "Overdue", "First warning"
        if person:
            person.score -= 1
        print("Decision: First Miss -> Overdue warning (-1 score)")

    save_data(house)


# =====================================================================
# SECTION 9: BAR CHART HELPER - Written by Chaitanya
# =====================================================================

def bar_chart(title, data, unit="Rs."):
    """Print a horizontal text bar chart (longest bar = 20 '#')."""
    print(f"\n{title}")
    print("-" * 55)
    if not data:
        print("No data.")
        return
    max_val = max(data.values())
    total = sum(data.values())
    for label, val in data.items():
        bar = "#" * (int(val / max_val * 20) if max_val > 0 else 0)
        if unit == "%":
            print(f"  {label:<18} | {bar:<20} {val:>5.1f}%")
        else:
            pct = val / total * 100 if total > 0 else 0
            print(f"  {label:<18} | {bar:<20} Rs.{val:>8.2f} ({pct:>4.1f}%)")


# =====================================================================
# SECTION 10: DATA DASHBOARD - Written by Dhwanika
# [EL Activity 7: Data Interpretation Challenge]
#   Summary tables : totals, per-roommate chore table (assigned/done/
#                    overdue/rate/score)
#   Charts         : spending by category, amount paid per roommate,
#                    chore completion rate
#   Insights       : top spending category, average expense size,
#                    % of paybacks saved by the optimizer, most
#                    consistent roommate with chores
# =====================================================================

def show_dashboard(house):
    if not house.roommates:
        print("No data available.")
        return

    paid, share, balances, raw_dues = get_balances(house)
    txns = optimize_debts(balances)

    cat_totals = {}
    for exp in house.expenses:
        cat_totals[exp.category] = cat_totals.get(exp.category, 0.0) + exp.amount
    total_spend = sum(cat_totals.values())

    print(f"\nRoommates: {len(house.roommates)} | Expenses: {len(house.expenses)} | "
          f"Total Spend: Rs. {total_spend:.2f}")

    if cat_totals:
        bar_chart("Spending by Category", cat_totals)
        bar_chart("Amount Paid per Roommate", paid)

    # stats[name] = [assigned, done, overdue]
    stats = {r.name: [0, 0, 0] for r in house.roommates}
    for c in house.chores:
        s = stats.setdefault(c.assigned_to, [0, 0, 0])
        s[0] += 1
        if c.status == "Completed":
            s[1] += 1
        elif c.status == "Overdue":
            s[2] += 1

    print(f"\n{'Roommate':<12} {'Assigned':>9} {'Done':>7} {'Overdue':>9} {'Rate':>9} {'Score':>7}")
    print("-" * 58)
    rates = {}
    for r in house.roommates:
        a, d, o = stats[r.name]
        rates[r.name] = d / a * 100 if a > 0 else 0.0
        print(f"{r.name:<12} {a:>9} {d:>7} {o:>9} {rates[r.name]:>8.1f}% {r.score:>+7}")

    if house.chores:
        bar_chart("Chore Completion Rate", rates, "%")

    print("\nKey Observations:")
    if cat_totals:
        top_cat = max(cat_totals, key=cat_totals.get)
        print(f"  - Highest spending category: {top_cat} "
              f"({cat_totals[top_cat] / total_spend * 100:.1f}% of total).")
        print(f"  - Average expense size: Rs. {total_spend / len(house.expenses):.2f}.")
    if raw_dues > 0:
        saved = (raw_dues - len(txns)) / raw_dues * 100
        print(f"  - Debt optimizer cut paybacks from {raw_dues} to {len(txns)} ({saved:.1f}% reduction).")
    if house.chores:
        best = max(rates, key=rates.get)
        print(f"  - Most consistent with chores: {best} ({rates[best]:.1f}%).")


# =====================================================================
# SECTION 11: DEMO DATA - Written by Chaitanya
# =====================================================================

def load_demo(house):
    if input("Overwrite existing CSV data with sample data? (y/n): ").strip().lower() != "y":
        return

    names = ["Bhavya", "Arpit", "Dhwanika", "Ayati", "Chaitanya"]
    house.roommates = [Roommate(n, s, True) for n, s in zip(names, [2, 1, 2, 0, 1])]

    house.expenses = [
        Expense("2026-11-15 10:30", "Monthly Groceries", "Groceries", "Bhavya", 2500, equal_split(names, 2500)),
        Expense("2026-11-16 14:15", "Wi-Fi Bill", "Utilities", "Arpit", 1000, equal_split(names, 1000)),
        Expense("2026-11-17 19:40", "Electricity Bill", "Utilities", "Dhwanika", 1500, equal_split(names, 1500)),
        Expense("2026-11-18 21:00", "Group Dinner", "Food & Dining", "Ayati", 900,
                {"Bhavya": 350, "Ayati": 300, "Chaitanya": 250}),
        Expense("2026-11-19 11:00", "Cleaning Supplies", "Household Supplies", "Chaitanya", 450,
                equal_split(names, 450)),
    ]

    house.chores = [Chore("2026-11-18", chore, name, "Completed", "Done on time")
                    for chore, name in zip(CHORES, names)]
    house.chores[3] = Chore("2026-11-18", "Grocery Run", "Ayati")  # still pending

    save_data(house)
    print("Sample demo data loaded.")


# =====================================================================
# SECTION 12: MAIN MENU - Written by Bhavya
# =====================================================================

MENU = [
    ("Manage Roommates", manage_roommates),
    ("Add Expense (Decision Tree)", add_expense),
    ("Sort Expenses (Bubble vs Insertion Sort)", sort_expenses),
    ("Settle Debts (Debt Optimizer)", settle_debts),
    ("Generate Chore Schedule", schedule_chores),
    ("Update Chore Status (Decision Tree)", update_chore),
    ("Data Dashboard (Tables & Graphs)", show_dashboard),
    ("Load Demo Data", load_demo),
]


def main():
    house = load_data()
    while True:
        print("\n" + "=" * 56)
        print("SHARED LIVING CHORE & EXPENSE OPTIMIZER".center(56))
        print("=" * 56)
        for i, (label, _) in enumerate(MENU, 1):
            print(f"{i}. {label}")
        print("0. Exit")
        print("=" * 56)

        choice = input("Choice: ").strip()
        if choice == "0":
            print("Goodbye!")
            break
        if choice.isdigit() and 1 <= int(choice) <= len(MENU):
            MENU[int(choice) - 1][1](house)
        else:
            print("Invalid choice.")
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()