import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import datetime, csv
import serial, time

root = tk.Tk()
root.title("Satellite System GUI")
root.geometry("800x600")

style = ttk.Style()
style.configure("TFrame", background="#bfbfbf")
style.configure("black.TLabel", background="#bfbfbf", font=("Helvetica", 16, "bold"))

time_readings = []
temperature_readings = []
light_intensity_readings = []
distance_readings = []

side_part = ttk.Frame(root, relief="solid", borderwidth=2, style="TFrame")
main_part = ttk.Frame(root, relief="solid", borderwidth=2, style="TFrame")
side_part.grid(row=0, column=0, sticky="nsew")
main_part.grid(row=0, column=1, sticky="nsew")

root.columnconfigure(0, weight=20)
root.columnconfigure(1, weight=80)
root.rowconfigure(0, weight=1)

header_label = ttk.Label(main_part, text="Scanning", style="black.TLabel")
header_label.pack(side="top", pady=(20, 0))

files_header = ttk.Label(side_part, text="Files", style="black.TLabel", font=("Helvetica", 14, "bold"))
files_header.pack(pady=(10, 0))

# --- Serial Port Setup ---
try:
    arduino_serial = serial.Serial('COM3', 57600, timeout=0)  # non-blocking
    time.sleep(2)
    print("Serial port opened successfully.")
except serial.SerialException as e:
    messagebox.showerror("Serial Connection Error", f"Could not connect to Arduino: {e}")
    arduino_serial = None
    print("Failed to open serial port.")

# --- Functions ---
def show_alert():
    messagebox.showwarning(
        "Object detected!",
        "An object has been detected too close by the ultrasonic sensor. Take necessary action."
    )

def read_and_update():
    """Reads data from the serial port and updates the GUI without blocking."""
    if not arduino_serial:
        return

    try:
        while arduino_serial.in_waiting > 0:
            data_line = arduino_serial.readline().decode('utf-8', errors='ignore').strip()
            if not data_line:
                continue

            if '!' in data_line:
                show_alert()
                data_line = data_line.replace('!', '')

            try:
                parts = data_line.split(',')
                values = {}
                for part in parts:
                    if ':' in part:
                        key, val = part.split(':', 1)
                        values[key.strip().upper()] = val.strip()

                if "TEMP" in values and "LIGHT" in values:
                    current_temp = float(values["TEMP"])
                    current_light = int(values["LIGHT"])
                    current_dist = float(values.get("DIST", 0))

                    current_time = datetime.datetime.now().strftime("%H:%M:%S")
                    time_readings.append(current_time)
                    temperature_readings.append(current_temp)
                    light_intensity_readings.append(current_light)
                    distance_readings.append(current_dist)

                    reading_table.insert("", "end", values=(
                        current_time,
                        f"{current_temp:.2f} °C",
                        current_light,
                        f"{current_dist:.2f} cm"
                    ))
                    reading_table.yview_moveto(1)
                else:
                    print(f"Malformed data: {data_line}")

            except (ValueError, IndexError) as e:
                print(f"Error parsing data: {data_line} - {e}")

    except serial.SerialException as e:
        print(f"Serial communication error: {e}")
        arduino_serial.close()

    root.after(50, read_and_update)  # keep GUI smooth

def clear_table_data():
    if not messagebox.askyesno("Confirm Clear", "Are you sure you want to clear ALL sensor data from the table?"):
        return
    for item in reading_table.get_children():
        reading_table.delete(item)
    time_readings.clear()
    temperature_readings.clear()
    light_intensity_readings.clear()
    distance_readings.clear()
    print("Table and global lists cleared.")

def save_data_to_file():
    if not temperature_readings:
        messagebox.showinfo("No Data", "There is no sensor data to save yet.")
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", ".csv"), ("All Files", ".*")]
    )

    if file_path:
        with open(file_path, "w", newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["Time", "Temperature (°C)", "Light Intensity", "Distance (cm)"])
            for i in range(len(temperature_readings)):
                writer.writerow([
                    time_readings[i],
                    temperature_readings[i],
                    light_intensity_readings[i],
                    distance_readings[i]
                ])
        messagebox.showinfo("Success", f"Data saved to:\n{file_path}")

# --- Table Setup ---
table_frame = ttk.Frame(main_part)
table_frame.pack(expand=True, fill="both", padx=10, pady=10)

columns = ("time", "temperature", "light_intensity", "distance")
reading_table = ttk.Treeview(table_frame, columns=columns, show="headings")
reading_table.heading("time", text="Current Time")
reading_table.heading("temperature", text="Temperature")
reading_table.heading("light_intensity", text="Light Intensity")
reading_table.heading("distance", text="Distance")
reading_table.column("time", width=100)
reading_table.column("temperature", width=120)
reading_table.column("light_intensity", width=120)
reading_table.column("distance", width=100)

scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=reading_table.yview)
reading_table.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")
reading_table.pack(expand=True, fill="both")

# --- Buttons ---
save_button = ttk.Button(side_part, text="Save Data to File", command=save_data_to_file)
save_button.pack(pady=(5, 10), padx=10)
clear_button = ttk.Button(main_part, text="Clear Table Data", command=clear_table_data)
clear_button.pack(pady=10, padx=10)

# --- Start Auto Reading ---
if arduino_serial:
    read_and_update()

# --- Distance alert checker ---
alert_active = False
def check_distance():
    global alert_active
    if distance_readings:
        last_dist = distance_readings[-1]
        if last_dist < 5.0 and not alert_active:
            show_alert()
            alert_active = True
        elif last_dist >= 5.0:
            alert_active = False
    root.after(500, check_distance)

check_distance()
root.mainloop()