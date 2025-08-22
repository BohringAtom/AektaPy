import pandas as pd
import numpy as np
import os
import re


class ARun:
    def __init__(self, file_path, name=None):
        if '\\' in file_path:
            print("Warning: Use slashes instead of backslashes in file paths.")
            file_path = file_path.replace('\\', '/')

        self.file_path = file_path
        self.file_name = os.path.splitext(os.path.basename(file_path))[0]

        if name is None:
            self.name = self.file_name
        else:
            self.name = name

        self.data = None
        self.read_file()

    def read_file(self):
        try:
            self.data = pd.read_csv(self.file_path, sep='\t', skiprows=0, encoding='utf-16', low_memory=False)
        except Exception as e:
            print(f"Error reading file: {e}")
            return

    def uv_datasets(self, wavelengths=None):
        datasets = {}
        col_names_tuple = self.uv_col_names(wavelengths)
        for col_name, wavelength in col_names_tuple:
            datasets[col_name] = self.dataset(col_name)
        return datasets

    def datasets(self, col_names=None):

        if col_names is None:
            col_names = self.column_names()

        datasets = {}
        for col_name in col_names:
            datasets[col_name] = self.dataset(col_name)
        return datasets

    def dataset(self, col_name):
        """
        single dataset by column name
        returns a tuple of x and y, e.g. ([1,2,3],[0.1,0.2,0.3])
        """
        col_number_x, col_number_y = self.col_name_to_number(col_name)
        if col_number_x is not None and col_number_y is not None:
            x_data = self.data.iloc[2:, col_number_x]
            y_data = self.data.iloc[2:, col_number_y]
            return x_data, y_data
        return None, None

    def get_units(self, col_name):
        col_number_x, col_number_y = self.col_name_to_number(col_name)

        if col_number_x is not None and col_number_y is not None:
            x_unit = self.data.iloc[1, col_number_x]
            y_unit = self.data.iloc[1, col_number_y]
            return x_unit, y_unit
        return None, None

    def columns(self):
        """ returns a dict of column names with their column indexes: {name: (x,y)}"""
        columns = {}
        for i in range(len(self.data.columns)):
            column = self.data.iloc[0, i]
            if pd.notna(column):
                col_number_y = i + 1
                col_number_x = i
                columns[str(column)] = (col_number_x, col_number_y)
        return columns

    def column_names(self):
        return list(self.columns().keys())

    def col_name_to_number(self, col_name):
        """Find column index for the dataset name"""
        col_number_x = None
        col_number_y = None

        for i in range(len(self.data.columns)):
            if str(self.data.iloc[0, i]) == col_name:
                col_number_y = i + 1
                col_number_x = i
                break

        return col_number_x, col_number_y

    def clean_data(self, x_data, y_data):
        x_data = pd.to_numeric(x_data, errors='coerce')
        y_data = pd.to_numeric(y_data, errors='coerce')
        return x_data, y_data

    def uv_col_name_to_wavelength(self, col_name, override_unknown_wavelength=None):
        match = re.search(r'(\d{3,})$', col_name)
        if match:
            wavelength = int(match.group(1))
        elif col_name == "UV": # if only one UV column is present, it might be only called "UV"
            if override_unknown_wavelength is None:
                wavelength = 280
            else:
                wavelength = override_unknown_wavelength
            print(f"Warning: Column '{col_name}' contains no wavelength. Assuming '{wavelength}'.")
        else:
            # 0 if no match is found
            wavelength = 0
        return wavelength

    def col_is_uv(self, col_name):
        return True if self.uv_col_name_to_wavelength(col_name) > 0 else False

    def uv_col_names(self, wavelengths=None):
        """
        returns a tuple of the actual column names with UV recordings (detected by unit) with the wavelength int (name str, wavelength int)
        If a list of wavelengths is given, it will return respective column names, otherwise it will return all
        """
        col_names = self.data.columns
        col_names = [name.strip() for name in col_names]
        uv_col_names = []

        for i in range(len(col_names)):

            if 'mAU' in str(self.data.iloc[1, i]):
                col_name = self.data.iloc[0, i - 1]

                if "TEMP" in col_name:
                    # Don't include the TEMP column (I assume that is the baseline)
                    continue
                if wavelengths is None:
                    print(self.uv_col_name_to_wavelength(col_name))
                    uv_col_names.append((col_name, self.uv_col_name_to_wavelength(col_name)))

                else:
                    for wavelength in wavelengths:
                        if str(wavelength) in str(col_name):
                            uv_col_names.append((col_name, wavelength))
        return uv_col_names

    def intervals(self, col_name):
        x_data, y_data = self.dataset(col_name)

        if x_data is None or y_data is None:
            print(f"Error: Data for column {col_name} is not available.")
            return []

        # Convert to numeric and drop NaN values
        x_data = pd.to_numeric(x_data, errors='coerce')
        y_data = y_data.dropna()  # Drop NaNs in phase names

        if x_data.empty or y_data.empty:
            print(f"Warning: Data for column {col_name} is empty after conversion.")
            return []

        phase_intervals = []

        previous_phase_start = None
        previous_phase_name = None

        for i in range(len(y_data)):
            phase_name = y_data.iloc[i]
            if pd.notna(phase_name):
                phase_start = x_data.iloc[i]
                if previous_phase_start is not None:
                    phase_intervals.append((previous_phase_name, (previous_phase_start, phase_start)))
                previous_phase_name = phase_name
                previous_phase_start = phase_start

        # Handle the last phase interval
        if previous_phase_name is not None:
            phase_end = x_data.iloc[-1] if not x_data.isna().iloc[-1] else float('inf')
            phase_intervals.append((previous_phase_name, (previous_phase_start, phase_end)))

        return phase_intervals

    def phases(self):
        return self.intervals(col_name="Run Log")

    def fractions(self):
        return self.intervals(col_name="Fraction")

    def peaks_to_x(self, fraction_selections):
        """
        fraction_selections which is a dict in the format {"Peak A":("1.B.12", "1.C.5"), "Peak B":("1.C.6", "1.C.8")}
        where the strings in the tuples must match the names of intervals in self.fractions()
        this function returns a dict where the fractions names are replaced by their x-value limits
        """
        peak_fractions = self.fractions()
        peak_xs = {}

        for peak, (start_fraction, end_fraction) in fraction_selections.items():
            start_x = end_x = None
            for frac_name, (frac_start, frac_end) in peak_fractions:
                if frac_name == start_fraction:
                    start_x = frac_start
                if frac_name == end_fraction:
                    end_x = frac_end
                if start_x is not None and end_x is not None:
                    break

            if start_x is not None and end_x is not None:
                print(f"{peak}: length {round(end_x - start_x, 1)}, center {round((end_x + start_x) / 2, 1)}")
                peak_xs[peak] = (start_x, end_x)
        return peak_xs

    def b_to_conc(self, conc_a, conc_b, column_name="Conc B"):
        """
        Calculate the concentration of a component in the mixture based on Conc B values.

        Parameters:
        conc_a (float): The molar concentration of the chemical in component A.
        conc_b (float): The molar concentration of the chemical in component B.
        column_name (str): The column name for the Conc B dataset (default: "Conc B").

        Returns:
        pd.DataFrame: A new DataFrame with the calculated concentration dataset.
        """
        conc_b_dataset = self.datasets([column_name])

        if column_name not in conc_b_dataset:
            raise KeyError(f"Error: {column_name} dataset not found.")

        # Extract x and y data
        x_data, b_data = conc_b_dataset[column_name]

        # Ensure numeric conversion
        x_data = pd.to_numeric(x_data, errors='coerce')
        b_data = pd.to_numeric(b_data, errors='coerce') / 100  # Convert percentages to fractions

        # Drop NaN values
        valid_indices = ~x_data.isna() & ~b_data.isna()
        x_data = x_data[valid_indices]
        b_data = b_data[valid_indices]

        # Calculate complementary fraction for component A
        a_data = 1 - b_data
        conc = (conc_a * a_data) + (conc_b * b_data)

        # column name and empty string in row 0, then units in row 1, then data
        x_data = pd.concat([pd.Series(["Concentration", pd.Series(["ml"]), x_data]), x_data.reset_index(drop=True)], ignore_index=True)
        conc = pd.concat([pd.Series(["", pd.Series(["mM"]), conc]), conc.reset_index(drop=True)], ignore_index=True)

        return {"Concentration": (x_data, conc)}
