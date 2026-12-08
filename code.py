# Standard LED presets: {key: (Name, Typical Forward Voltage V, Forward Current mA)}
LED_PRESETS = {
    "1": ("Red (Standard)", 2.0, 20.0),
    "2": ("Yellow / Amber", 2.1, 20.0),
    "3": ("Green (Standard)", 2.2, 20.0),
    "4": ("Blue (High-Brightness)", 3.2, 20.0),
    "5": ("White (High-Brightness)", 3.3, 20.0),
    "6": ("Infrared (IR)", 1.2, 20.0),
    "7": ("Ultraviolet (UV)", 3.5, 20.0),
}

# Standard Battery presets: {key: (Name, Nominal Voltage V, Capacity mAh)}
BATTERY_PRESETS = {
    "1": ("1x AA Alkaline", 1.5, 2500.0),
    "2": ("2x AA Alkaline (Series)", 3.0, 2500.0),
    "3": ("4x AA Alkaline (Series)", 6.0, 2500.0),
    "4": ("9V Alkaline Block", 9.0, 550.0),
    "5": ("18650 Li-Ion Cell", 3.7, 3000.0),
    "6": ("LiPo Pack (1S)", 3.7, 1000.0),
    "7": ("CR2032 Coin Cell", 3.0, 225.0),
    "8": ("12V Sealed Lead-Acid (SLA)", 12.0, 7000.0),
}

# Storing standard E12 resistor multipliers and wattage ratings in tuples so they cannot be modified.
E12_BASE_VALUES = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)
STANDARD_WATTAGES = (0.125, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0)

# Practical battery usable capacity factor (accounts for voltage sag & discharge curve)
BATTERY_DERATING_FACTOR = 0.80


#INPUT VALIDATION HELPER FUNCTIONS (CRASH-PROOFING)


def get_valid_float(prompt, min_val=0.0):
    while True:
        try:
            value = float(input(prompt).strip())
        except ValueError:
            print("Invalid Input: Please enter a numeric value (e.g., 5 or 3.3).")
        else:
            if value <= min_val:
                print(f"Invalid Input: Value must be greater than {min_val}.")
            else:
                return value                 
                    

# Defining a user-defined function using a while loop and try-except-else block to validate whole numbers.
def get_valid_int(prompt, min_val=1, max_val=None):
    # Prompt the user until valid integer within [min_val, max_val] is entered.

    while True:
        try:
            value = int(input(prompt).strip())
        except ValueError:
            print("Invalid Input: Please enter a whole number.")
        else:
            if value < min_val:
                print(f"Invalid Input: Value must be at least {min_val}.")
            elif max_val is not None and value > max_val:
                print(f"Invalid Input: Value must not exceed {max_val}.")
            else:
                return value


# Defining a user-defined function to ensure the user picks a valid option from a list.
def get_valid_choice(prompt, valid_options):
# Prompt the user until their input matches one of the allowed string options.

    while True:
        choice = input(prompt).strip().upper()
        if choice in valid_options:
            return choice
        else:
            print("Invalid Input: Please choose from", valid_options)        
        

#CORE ELECTRICAL ENGINEERING CALCULATION FUNCTIONS

# Defining a function using nested for loops to find the next highest commercial E12 resistor value.
def find_standard_e12_resistor(exact_ohms):
#Generate E12 values across decades from 1 ohm to 10MOhm
    for exponent in range(0, 7):
        multiplier = 10 ** exponent
        for base in E12_BASE_VALUES:
            candidate = round(base * multiplier, 2)
            if candidate >= exact_ohms:
                return candidate
    return round(exact_ohms, 2)

# Defining a function to apply a 2x thermal safety factor and pick a standard resistor wattage rating.    
def select_safe_wattage(power_watts):
    recommended_min =  power_watts * 2.0
    for rating in STANDARD_WATTAGES:
        if rating >= recommended_min:
            return rating
    return round(recommended_min, 2)

# Defining a function to format resistance cleanly into Ohms, kOhms, or MOhms.
def format_ohms(ohms):
    #format resistance cleanly into Ohms, kOhms, or MOhms for readability
    if ohms >= 1000000:
        return f"{ohms / 1000000:.2f} MΩ"
    elif ohms >= 1000:
        return f"{ohms / 1000:.2f} kΩ"
    else:
        return f"{ohms:.2f} Ω"

# Defining a function to compute resistance, actual current, power dissipation, and circuit efficiency.
def calculate_led_circuit(supply_v, led_vf, led_if_ma, led_qty, config):
    target_current_a = led_if_ma / 1000.0

    # Using an if-else statement to separate Series and Parallel circuit formulas.
    if config == "SERIES":
        # In series, forward voltages add up while current remains identical.
        branch_vf = led_vf * led_qty
        resistor_count = 1
        voltage_drop_r = supply_v - branch_vf
        exact_ohms = voltage_drop_r / target_current_a
        std_ohms = find_standard_e12_resistor(exact_ohms)
        actual_branch_a = voltage_drop_r / std_ohms
        total_current_a = actual_branch_a
    else:
        # In parallel (or single), each LED gets its own current-limiting resistor.
        branch_vf = led_vf
        resistor_count = led_qty
        voltage_drop_r = supply_v - branch_vf
        exact_ohms = voltage_drop_r / target_current_a
        std_ohms = find_standard_e12_resistor(exact_ohms)
        actual_branch_a = voltage_drop_r / std_ohms
        total_current_a = actual_branch_a * led_qty

    # Computing resistor heat dissipation (P = I^2 * R) and overall circuit efficiency.
    power_per_resistor_w = (actual_branch_a ** 2) * std_ohms
    safe_wattage_w = select_safe_wattage(power_per_resistor_w)
    total_led_power_w = (led_vf * actual_branch_a) * led_qty
    total_supply_power_w = supply_v * total_current_a
    efficiency_pct = (total_led_power_w / total_supply_power_w) * 100.0

    # Returning all calculated values in a dictionary.
    return {
        "supply_v": supply_v,
        "led_vf": led_vf,
        "target_if_ma": led_if_ma,
        "led_qty": led_qty,
        "config": config,
        "resistor_count": resistor_count,
        "exact_ohms": exact_ohms,
        "std_ohms": std_ohms,
        "actual_branch_ma": actual_branch_a * 1000.0,
        "total_current_ma": total_current_a * 1000.0,
        "power_per_resistor_w": power_per_resistor_w,
        "safe_wattage_w": safe_wattage_w,
        "total_power_mw": total_supply_power_w * 1000.0,
        "efficiency_pct": efficiency_pct,
    }




#  Led Circuit Designer

# Defining a function to print a formatted engineering report for a single LED circuit.
def display_circuit_result(res):
    print("\n" + "-" * 65)
    print(f"DESIGN RESULTS: {res['name'].upper()}".center(65))
    print("-" * 65)
    print("LED Type & Config:".ljust(26) + f"{res['led_type']} ({res['led_qty']}x {res['config']})")
    print("Supply Voltage (Vs):".ljust(26) + f"{res['supply_v']:.2f} V")
    print("Exact Resistor Needed:".ljust(26) + f"{format_ohms(res['exact_ohms'])}")
    print("Recommended E12 Value:".ljust(26) + f"{format_ohms(res['std_ohms'])} (Qty: {res['resistor_count']})")
    print("Actual LED Current:".ljust(26) + f"{res['actual_branch_ma']:.2f} mA (Target: {res['target_if_ma']:.1f} mA)")
    print("Total Circuit Current:".ljust(26) + f"{res['total_current_ma']:.2f} mA")
    print("Resistor Dissipation:".ljust(26) + f"{res['power_per_resistor_w'] * 1000:.2f} mW ({res['power_per_resistor_w']:.4f} W)")
    print("Min Safe Power Rating:".ljust(26) + f"{res['safe_wattage_w']} W (includes 2x safety margin)")
    print("Total Power & Eff.:".ljust(26) + f"{res['total_power_mw']:.2f} mW | Efficiency: {res['efficiency_pct']:.1f}%")
    print("-" * 65)


# Defining a function to gather user inputs, check electrical feasibility, and save the circuit.
def design_led_circuit(circuit_log):
    print("\n" + "=" * 65 + "\n" + "MODULE 1: LED RESISTOR & POWER CALCULATOR".center(65) + "\n" + "=" * 65)

    circuit_name = input("Enter the name of the circuit (e.g., Power Indicator): ").strip()
    if circuit_name == "":
        circuit_name = f"LED Circuit #{len(circuit_log) + 1}"

    # Step 1: Selecting LED type from presets or entering custom values.
    print("\nSelect type of LED:")
    for key, led_data in LED_PRESETS.items():
        name = led_data[0]
        vf = led_data[1]
        if_ma = led_data[2]
        print(f"  [{key}] {name:<25} (Vf = {vf:.1f} V, If = {if_ma:.0f} mA)")
    print("  [8] Custom LED Specifications")

    led_choice = get_valid_choice("Choose LED option (1-8): ", ["1", "2", "3", "4", "5", "6", "7", "8"])
    if led_choice == "8":
        led_type = input("  Enter custom label of LED: ").strip()
        if led_type == "":
            led_type = "Custom LED"
        led_vf = get_valid_float("  Enter LED Forward Voltage Vf (V): ", 0.0)
        led_if_ma = get_valid_float("  Enter LED Target Current If (mA): ", 0.0)
    else:
        led_type = LED_PRESETS[led_choice][0]
        led_vf = LED_PRESETS[led_choice][1]
        led_if_ma = LED_PRESETS[led_choice][2]

    # Step 2: Entering LED quantity and selecting Series or Parallel wiring.
    led_qty = get_valid_int("\nEnter number of LEDs (1-50): ", 1, 50)
    if led_qty == 1:
        config = "SINGLE"
    else:
        print("\nSelect LED Wiring Configuration:")
        print("  [S] Series   (1 shared resistor; requires Vs > Qty * Vf)")
        print("  [P] Parallel (1 resistor per LED; best practice for equal brightness)")
        cfg_input = get_valid_choice("Choose configuration (S/P): ", ["S", "P"])
        if cfg_input == "S":
            config = "SERIES"
        else:
            config = "PARALLEL"

    # Step 3: Validating that the Power Supply Voltage is higher than the required LED voltage drop.
    if config == "SERIES":
        min_required_v = led_vf * led_qty
    else:
        min_required_v = led_vf

    while True:
        supply_v = get_valid_float(f"\nEnter Power Supply Voltage Vs (V) [must be > {min_required_v:.2f} V]: ", 0.0)
        if supply_v <= min_required_v:
            print(f"Invalid Input: Supply voltage ({supply_v:.2f} V) is too low.")
            print(f"Your LED setup requires more than {min_required_v:.2f} V to light up.")
        else:
            break

    # Step 4: Running the calculation function and adding the circuit name and LED type.
    result = calculate_led_circuit(supply_v, led_vf, led_if_ma, led_qty, config)
    result["name"] = circuit_name
    result["led_type"] = led_type

    # Step 5: Displaying the computed results.
    display_circuit_result(result)

    # Step 6: Asking the user if they want to save the circuit using .append().
    save_opt = get_valid_choice("\nSave this circuit to your Breadboard Project Log? (Y/N): ", ["Y", "N"])
    if save_opt == "Y":
        circuit_log.append(result)
        print(f">> SUCCESS: '{circuit_name}' has been saved! Total circuits in log: {len(circuit_log)}")

# Defining a function to display all saved circuits in an aligned table and track unique LEDs with a set.
def view_circuit_log(circuit_log):
    print("\n" + "=" * 88 + "\n" + "MODULE 2: SAVED BREADBOARD CIRCUIT LOG".center(88) + "\n" + "=" * 88)

    if len(circuit_log) == 0:
        print("No circuits saved yet. Use Option 1 to design and save a circuit.")
        return

    print(f"{'#':<3} {'Circuit Name':<20} {'LED Type':<18} {'Cfg':<8} {'Vs(V)':>6} {'E12 Res':>10} {'Watt':>6} {'I_tot(mA)':>10}")
    print("-" * 88)

    total_current_ma = 0.0
    # Using a set to store unique LED types without duplicates.
    unique_led_types = set()

    for i in range(len(circuit_log)):
        item = circuit_log[i]
        total_current_ma += item["total_current_ma"]
        unique_led_types.add(item["led_type"])
        print(
            f"{i + 1:<3} {item['name'][:19]:<20} {item['led_type'][:17]:<18} "
            f"{item['config']:<8} {item['supply_v']:>6.1f} "
            f"{format_ohms(item['std_ohms']):>10} {item['safe_wattage_w']:>5.2f}W "
            f"{item['total_current_ma']:>10.2f}"
        )

    print("-" * 88)
    print(f"Total Combined Current Draw : {total_current_ma:.2f} mA")
    print("Unique LED Types Used       :", ", ".join(unique_led_types))
    print("=" * 88)


# Defining a function to edit a saved circuit's LED quantity or delete a circuit from the list.
def manage_circuit_log(circuit_log):
    view_circuit_log(circuit_log)
    if len(circuit_log) == 0:
        return

    print("\n--- Troubleshooting: Edit or Delete Circuits ---")
    print("  [E] Edit a saved circuit's LED quantity")
    print("  [D] Delete a saved circuit")
    print("  [B] Back to Main Menu")
    action = get_valid_choice("Choose action (E/D/B): ", ["E", "D", "B"])

    if action == "B":
        return

    index = get_valid_int(f"Enter circuit # (1-{len(circuit_log)}): ", 1, len(circuit_log)) - 1

    if action == "D":
        # Using .pop() to remove the selected circuit from the list.
        removed = circuit_log.pop(index)
        print(f">> SUCCESS: Deleted circuit '{removed['name']}'.")
    elif action == "E":
        target = circuit_log[index]
        new_qty = get_valid_int(f"Enter new LED quantity for '{target['name']}' (1-50): ", 1, 50)

        if new_qty == 1:
            new_config = "SINGLE"
        elif target["config"] == "SINGLE":
            new_config = "PARALLEL"
        else:
            new_config = target["config"]

        # Checking if the existing supply voltage can still power the new quantity in series.
        if new_config == "SERIES" and target["supply_v"] <= (target["led_vf"] * new_qty):
            print("Invalid Input: Supply voltage is too low for that many LEDs in series.")
            return

        updated = calculate_led_circuit(
            target["supply_v"], target["led_vf"], target["target_if_ma"], new_qty, new_config
        )
        updated["name"] = target["name"]
        updated["led_type"] = target["led_type"]
        # Updating the dictionary inside the circuit_log list.
        circuit_log[index].update(updated)
        print(f">> SUCCESS: '{updated['name']}' has been updated.")
        display_circuit_result(circuit_log[index])


# Part VI. Module 4 - Battery Runtime Estimator and Discharge Simulator

# Defining a function to compute ideal/practical battery runtime and simulate battery discharge.
def simulate_battery_runtime(circuit_log):
    print("\n" + "=" * 65 + "\n" + "MODULE 3: BATTERY RUNTIME & DISCHARGE SIMULATOR".center(65) + "\n" + "=" * 65)

    # Step 1: Selecting a battery preset or entering custom battery specs.
    print("Select Battery Source:")
    for key, bat_data in BATTERY_PRESETS.items():
        name = bat_data[0]
        volt = bat_data[1]
        cap_mah = bat_data[2]
        print(f"  [{key}] {name:<28} ({volt:>4.1f} V | {cap_mah:>6.0f} mAh)")
    print("  [9] Custom Battery Capacity")

    bat_choice = get_valid_choice("Choose battery option (1-9): ", ["1", "2", "3", "4", "5", "6", "7", "8", "9"])
    if bat_choice == "9":
        bat_name = input("  Enter custom battery name: ").strip()
        if bat_name == "":
            bat_name = "Custom Battery"
        bat_voltage = get_valid_float("  Enter battery voltage (V): ", 0.0)
        bat_capacity_mah = get_valid_float("  Enter battery capacity (mAh): ", 0.0)
    else:
        bat_name = BATTERY_PRESETS[bat_choice][0]
        bat_voltage = BATTERY_PRESETS[bat_choice][1]
        bat_capacity_mah = BATTERY_PRESETS[bat_choice][2]

    # Step 2: Getting total load current from the saved circuit log or manual input.
    total_load_ma = 0.0
    if len(circuit_log) > 0:
        print("\nLoad Current Source:")
        print("  [1] Use combined current from Saved Breadboard Log")
        print("  [2] Enter total load current manually (mA)")
        load_src = get_valid_choice("Choose source (1/2): ", ["1", "2"])
        if load_src == "1":
            for item in circuit_log:
                total_load_ma += item["total_current_ma"]
            print(f">> Loaded {len(circuit_log)} circuit(s) totaling {total_load_ma:.2f} mA.")
        else:
            total_load_ma = get_valid_float("Enter total circuit current draw (mA): ", 0.0)
    else:
        total_load_ma = get_valid_float("\nEnter total circuit current draw (mA): ", 0.0)

    # Step 3: Using a try-except-else block to compute ideal and practical runtime safely.
    try:
        ideal_hours = bat_capacity_mah / total_load_ma
    except ZeroDivisionError:
        print("Invalid Input: Load current cannot be zero.")
        return
    else:
        practical_hours = ideal_hours * BATTERY_DERATING_FACTOR
        usable_mah = bat_capacity_mah * BATTERY_DERATING_FACTOR

    print("\n" + "-" * 65)
    print(f"BATTERY RUNTIME SUMMARY: {bat_name.upper()}".center(65))
    print("-" * 65)
    print("Voltage & Capacity:".ljust(28) + f"{bat_voltage:.1f} V | {bat_capacity_mah:.0f} mAh")
    print("Total Load Current Draw:".ljust(28) + f"{total_load_ma:.2f} mA")
    print("Ideal Runtime (100% Cap):".ljust(28) + f"{ideal_hours:.2f} hours ({ideal_hours / 24:.2f} days)")
    print("Practical Runtime (80% Cap):".ljust(28) + f"{practical_hours:.2f} hours ({practical_hours / 24:.2f} days)")
    print("-" * 65)

    # Step 4: Running a 10-step battery discharge simulation using a for loop.
    run_sim = get_valid_choice("\nRun Battery Discharge Simulation Table? (Y/N): ", ["Y", "N"])
    if run_sim == "N":
        return

    print("\nBATTERY DISCHARGE SIMULATION (Based on 80% Usable Capacity)")
    print(f"{'Elapsed (hrs)':<15} {'Rem. mAh':>10} {'Charge %':>10}  {'Battery Level':<22} {'Status'}")
    print("-" * 72)

    steps = 10
    time_step = practical_hours / steps

    for step in range(steps + 1):
        elapsed_hr = step * time_step
        consumed_mah = total_load_ma * elapsed_hr
        remaining_mah = usable_mah - consumed_mah
        if remaining_mah < 0:
            remaining_mah = 0.0

        pct = (remaining_mah / usable_mah) * 100.0
        filled_blocks = int(round(pct / 5.0))
        bar = "[" + ("#" * filled_blocks) + ("-" * (20 - filled_blocks)) + "]"

        # Classifying the battery status using an if-elif-else statement.
        if pct > 50.0:
            status = "HEALTHY"
        elif pct > 20.0:
            status = "MODERATE"
        elif pct > 0.0:
            status = "LOW BATTERY!"
        else:
            status = "DEPLETED"

        print(f"{elapsed_hr:<15.2f} {remaining_mah:>10.1f} {pct:>9.1f}%  {bar:<22} {status}")

    print("-" * 72)


# Part VII. Module 5 - Reference Tables

# Defining a function to display quick EE reference values and formulas.
def display_reference_tables():
    print("\n" + "=" * 65 + "\n" + "ELECTRICAL ENGINEERING PROTOTYPING REFERENCE".center(65) + "\n" + "=" * 65)
    print("Typical LED Specifications:")
    for key, led_data in LED_PRESETS.items():
        print(f"  - {led_data[0]:<25}: Vf = {led_data[1]:.1f} V | Typical If = {led_data[2]:.0f} mA")

    print("\nStandard E12 Resistor Multipliers (10% Tolerance):")
    print(" ", E12_BASE_VALUES)

    print("\nKey Formulas Used:")
    print("  - Resistor Value  : R = (Vs - Vf_total) / If")
    print("  - Resistor Power  : P_R = (I_actual ** 2) * R_std  (2x safety margin)")
    print("  - Practical Life  : Hours = (Capacity_mAh / I_total_mA) * 0.80")
    print("=" * 65)


# Part VIII. Main Menu Function and Program Execution

# Defining the main menu function using a while loop so the user can run multiple calculations.
def main_menu():
    circuit_log = []

    print("=" * 65 + "\n" + "BASIC BATTERY RUNTIME & LED RESISTOR ESTIMATOR".center(65) + "\n" + "=" * 65)

    while True:
        print("\nMAIN MENU:")
        print("  [1] Design LED Circuit & Calculate Resistor")
        print("  [2] View Saved Breadboard Circuit Log")
        print("  [3] Edit or Delete a Saved Circuit")
        print("  [4] Battery Runtime Estimator & Discharge Simulator")
        print("  [5] View LED & E12 Resistor Reference Guide")
        print("  [6] Exit Program")

        choice = get_valid_choice("\nSelect an option (1-6): ", ["1", "2", "3", "4", "5", "6"])

        if choice == "1":
            design_led_circuit(circuit_log)
        elif choice == "2":
            view_circuit_log(circuit_log)
        elif choice == "3":
            manage_circuit_log(circuit_log)
        elif choice == "4":
            simulate_battery_runtime(circuit_log)
        elif choice == "5":
            display_reference_tables()
        elif choice == "6":
            print("\nExiting program. Safe prototyping!")
            break


# Calling the main_menu() function to start the program.
main_menu()