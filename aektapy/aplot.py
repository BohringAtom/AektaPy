import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

class APlot():
    def __init__(self, runs, plt_colors=None, plt_linestyles=None, plt_figsize=None):
        self.runs = runs

        plt.rcParams['font.sans-serif'] = ['Roboto', 'Montserrat', 'Tahoma', 'DejaVu Sans', 'Lucida Grande', 'Verdana']
        plt.rcParams['font.family'] = 'sans-serif'

        self.col_name_conductivity = "Cond"
        self.col_name_gradient = "Conc B"
        if plt_figsize is None:
            self.allow_resize = True
            cm_to_inches = 1 / 2.54
            self.plt_figsize = (32.35 * cm_to_inches, 14.31 * cm_to_inches)
        else:
            self.allow_resize = False
            self.plt_figsize = plt_figsize

        self.plt_colors_override = plt_colors
        self.plt_colors_uv = ['#0028A5', '#A4D233', '#BF0D3E']
        self.plt_colors_uv_i = 0
        self.default_linestyles = ['-', ':', '--', '-.']
        self.plt_linestyles_override = plt_linestyles

        self.plt_line_i = 0
        self.plt_col_type_i = 0
        self.plt_zorder = 2

        # create primary plot
        self.fig1, self.ax1 = plt.subplots(sharex='all', figsize=self.plt_figsize)

        # store all figures and axes (e.g. access primary axis with self.axs[0])
        self.figs = []
        self.axs = []
        self.figs.append(self.fig1)
        self.axs.append(self.ax1)

        # self.labels are needed to create the legends
        self.legend_handles = []
        self.legend_labels = []

        # as default, select all self.runs with which APlot is instantiated
        self.default_run_indices = list(range(len(self.runs)))

        self.plotted_col_types = {}

    def append_legend_handles_labels(self, new_handle, new_label):
        """
        matplotlib legend handles and labels need to be extracted from each subplot and added to the list
        to correctly display a single legend for multiple overlayed subplots (that are needed for plots
        with different y-axis)
        """
        self.legend_handles = self.legend_handles + new_handle
        self.legend_labels = self.legend_labels + new_label
        return None

    @staticmethod
    def is_numeric(n):
        try:
            float(n)
        except:
            return False
        return True

    def next_plot_line(self, col_type):
        """ returns the next color of self.plt_colors_override """

        if col_type not in self.plotted_col_types.keys():
            self.plotted_col_types[col_type] = 0

        if self.plt_colors_override is not None:
            color = self.plt_colors_override[self.plt_line_i % len(self.plt_colors_override)]
        else:
            print(f"col_type: {col_type}")
            if self.is_numeric(col_type):
                color = self.plt_colors_uv[self.plt_colors_uv_i % len(self.plt_colors_uv)]
                self.plt_colors_uv_i += 1
                # TODO for multiple UV280 changes color and linetype. need to correct that. maybe also through the SEC function, Otherwise could also only change color if the UV wavelength is different
            elif col_type == 'mS/cm':
                color = '#FC4C02'
            elif col_type == '%':  # TODO doesnt work?? NoneType
                color = '#FFC845'
            else:
                blue = ['#1E3957', '#1E3957', '#1E3957', '#1E3957']
                color = blue[self.plt_line_i % len(blue)]

        if self.plt_linestyles_override is not None:
            # if plt_linestyles_override defined, just work through the list for EACH plot
            linestyle = self.plt_linestyles_override[self.plt_line_i % len(self.plt_linestyles_override)]
        else:
            # otherwise only switch if that col_type already occured
            linesytel_i = self.plotted_col_types[col_type]
            linestyle = self.default_linestyles[linesytel_i]

        # increment iterator
        self.plt_line_i += 1
        self.plotted_col_types[col_type] += 1

        return color, linestyle

    def next_plot_zorder(self):
        """
        to make that newer lines are attached behind the first
        (usually we want A280 in the front and then add all the other later),
        this returns an integer and every time it is called the integer is decremented
        """
        z = self.plt_zorder
        self.plt_zorder -= 0.001

        return z

    def prepare_data(self, columns=None, run_indices=None, function=None):

        if columns is None and function is None:
            raise ValueError("You must provide a list of columns or a function to plot")
        if run_indices is None:
            raise ValueError("You must provide a list of run indices to plot")

        # will be updated during loop:
        data_exists = False
        min_x, max_x = np.inf, -np.inf
        x_unit, y_unit = None, None
        plots = []

        for run_index in run_indices:

            run = self.runs[run_index]
            if columns is not None:
                data = run.datasets(columns)
            if function is not None:
                data = function

            # iterate over columns
            for i, (col_name, (x, y)) in enumerate(data.items()):

                col_type = None
                # Convert x and y to numeric
                x, y = pd.to_numeric(x, errors='coerce'), pd.to_numeric(y, errors='coerce')

                if not x.empty:
                    data_exists = True

                    # update min_x and max_x as iterating through data.items()
                    min_x, max_x = min(min_x, x.min()), max(max_x, x.max())

                    y_unit = run.get_units(col_name)[1]

                    # legend label for different columns
                    col_label = ""
                    # col_type is generally just the unit as its mostly unique
                    col_type = y_unit

                    if y_unit == "mAU":
                        wavelength = run.uv_col_name_to_wavelength(col_name)
                        col_label = fr"$A_{{{str(wavelength)} \mathrm{{nm}}}}$"
                        # if this column is UV-data, write the wavelength into col_type
                        col_type = wavelength
                    elif y_unit == "mS/cm":
                        col_label = fr"$\sigma$"
                    elif y_unit == "%":
                        col_label = r"$c_B$"
                    else:
                        col_label = col_name

                    # legend label for different runs
                    run_label = run.name if len(run_indices) > 1 else ""

                    if columns is not None and len(columns) > 1 and len(run_indices) > 1:
                        label = f"{run_label} ({col_label})"
                    elif len(run_indices) > 1:
                        label = run_label
                    else:
                        label = col_label

                    plots.append((x, y, label, self.next_plot_zorder(), col_type))

                # only during first iteration define units for main axis
                if x_unit is None or y_unit is None:
                    x_unit, y_unit = run.get_units(col_name)

        if not data_exists:
            raise ValueError("No data found (x was empty).")

        return plots, min_x, max_x, x_unit, y_unit

    def primary(self, columns=None, run_indices=None, fractions=None):
        """
        creates a basic matplotlib object that contains data, defines the x-axis and the first y-axis (which can still be multiple datasets)
        columns:    list of columns to plot
        runs:       index of self.runs to plot
        """
        if run_indices is None:
            run_indices = self.default_run_indices

        plots, min_x, max_x, x_unit, y_unit = self.prepare_data(columns, run_indices)

        for x, y, label, zorder, col_type in plots:
            color, linestyle = self.next_plot_line(col_type)
            self.axs[0].plot(x, y, label=label, color=color, linestyle=linestyle, zorder=zorder)

        # plots[0][3] is the col_type of the first dataset, which is the wavelength for all if len(columns) == 1
        wavelength = plots[0][4]
        lambda_label = fr" at ${str(wavelength)} \, \mathrm{{nm}}$" if len(columns) == 1 and len(
            run_indices) > 1 else ""

        plt.xlim(min_x, max_x)

        x_label = 'Retention / mL' if x_unit == 'ml' else x_unit
        y_label = f'Absorbance{lambda_label} / mAU' if y_unit == 'mAU' else y_unit
        self.axs[0].set_xlabel(x_label)
        self.axs[0].set_ylabel(y_label)

        # see description of self.append_legend_handles_labels
        handles, labels = self.axs[0].get_legend_handles_labels()
        self.append_legend_handles_labels(handles, labels)

        return plt

    def additional(self, columns=None, run_indices=None, function=None):
        """
        adds an additional plot that shares the same x-axis as ax1
        as ax2 remains local, this can be called multiple times
        """
        if run_indices is None:
            run_indices = self.default_run_indices

        ax2 = self.axs[0].twinx()

        plots, min_x, max_x, x_unit, y_unit = self.prepare_data(columns, run_indices, function)
        print(y_unit)
        # TODO Units are None for the Concentration function, correct that
        for x, y, label, zorder, col_type in plots:
            color, linestyle = self.next_plot_line(col_type)
            ax2.plot(x, y, label=label, color=color, linestyle=linestyle, zorder=zorder)
        ax2.set_zorder(0)
        self.set_ylabel(ax2, y_unit)

        # whenever an additional plot is added, increment the whole zorder stack of other axes
        for axis in self.axs:
            axis.set_zorder(axis.get_zorder() + 1)
            axis.patch.set_visible(False)

        # add this axis to the list os axes
        self.axs.append(ax2)

        # see description of self.append_legend_handles_labels
        handles, labels = ax2.get_legend_handles_labels()
        self.append_legend_handles_labels(handles, labels)

        return ax2

    @staticmethod
    def set_ylabel(ax, unit):
        """
        sets the y-axis label on respective axis ax, based on the unit input
        """
        if unit == "mS/cm":
            ax.set_ylabel(fr"Conductivity / $\mathrm{{mS\,cm}}^{{-1}}$")
        elif unit == "%":
            ax.set_ylabel(fr"Concentration B / %")
        elif unit == "mM":
            ax.set_ylabel(fr"Concentration / $\mathrm{{m}}\textsc{{m}}$")
        elif unit == "M":
            ax.set_ylabel(fr"Concentration / $\textsc{{m}}$")
        else:
            ax.set_ylabel(unit)

    def uv(self, wavelengths=None, run_indices=None):
        """
        calls primary()
        wavelengths:    optional list of wavelengths, e.g. [280, 260, 410], if not defined it will find all UV data
                        for a single number in run_indices or choose a wavelength of 280 if multiple indices exist
        """
        if run_indices is None:
            run_indices = self.default_run_indices

        #        if len(run_indices) > 1 and wavelengths is None:     ---- HOTFIX for datasets where columns are called "UV"
        #            wavelengths = [280]

        uv_col_names = []
        for run_index in run_indices:
            for uv_col_name, wavelength in self.runs[run_index].uv_col_names(wavelengths):
                # TODO might trigger issue when one run has other UV signals than other
                if uv_col_name not in uv_col_names:
                    uv_col_names.append(uv_col_name)
        self.primary(columns=uv_col_names, run_indices=run_indices)

    def add_conductivity(self, run_indices=None):
        if run_indices is None:
            run_indices = self.default_run_indices

        self.additional(columns=[self.col_name_conductivity], run_indices=run_indices)

    def legend(self, loc="best", framealpha=0.5, frame_linewidth=0.0):
        """
        adds a legend on the plot (primary axis)
        """
        self.axs[0].legend(self.legend_handles, self.legend_labels, loc=loc,
                           framealpha=framealpha).get_frame().set_linewidth(frame_linewidth)

    def sec(self, wavelengths=None, run_indices=None, show_legend=True):
        if run_indices is None:
            run_indices = self.default_run_indices

        self.uv(wavelengths=wavelengths, run_indices=run_indices)

        if len(run_indices) == 1:
            self.add_conductivity(run_indices=run_indices)
            self.add_fractions(run_indices=run_indices)

        if show_legend:
            self.legend()

        return plt

    def add_gradient(self, run_indices=None):
        if run_indices is None:
            run_indices = self.default_run_indices

        self.additional(columns=[self.col_name_gradient], run_indices=run_indices)

        # TODO allow possibility to add buffer components to legend

    def add_concentration(self, run_index=0, conc_a=0, conc_b=None, unit=None, component_b=None):
        """
        works only with one single index
        """
        if conc_b is None:
            raise ValueError("conc_a and conc_b must be defined")

        self.additional(run_indices=[run_index], function=self.runs[run_index].b_to_conc(conc_a, conc_b))

        # TODO change y-axis lab and legend

    def add_fractions(self, run_indices=[0], fractions=None, label_every_narrow=2, fractions_as_ticks=True):
        run = self.runs[run_indices[0]]
        all_fractions = run.fractions()

        if fractions is not None:
            range_dict = run.peaks_to_x(fraction_selections=fractions)
            allowed_ranges = list(range_dict.values())
        else:
            allowed_ranges = [(-float("inf"), float("inf"))]

        y_max = self.axs[0].get_ylim()[1]
        label_y = y_max * 0.98
        narrow_counter = 0

        tick_positions = []
        tick_labels = []

        for name, (start, end) in all_fractions:
            for range_start, range_end in allowed_ranges:
                if start >= range_start and end <= range_end:
                    self.axs[0].axvline(x=start, color="#cccccc", linestyle="-", linewidth=0.5, zorder=-1)

                    width = end - start
                    show_label = False

                    if width >= 1:
                        narrow_counter = 0  # reset
                        show_label = True
                    elif width >= 0.25:
                        narrow_counter += 1
                        if narrow_counter % label_every_narrow == 0:
                            show_label = True

                    short_name = self.fraction_name_short(name)
                    x_center = (start + end) / 2

                    if fractions_as_ticks:
                        # Always add tick at center
                        tick_positions.append(x_center)
                        # Only add label every nth narrow fraction (same logic)
                        if show_label:
                            tick_labels.append(short_name)
                        else:
                            tick_labels.append('')  # empty label to keep tick but no text
                    else:
                        if show_label:
                            self.axs[0].text(x_center, label_y, short_name, ha='center', va='top', fontsize=6,
                                             color='#888888')

                    break

        last_end = all_fractions[-1][1][1]
        for range_start, range_end in allowed_ranges:
            if last_end <= range_end:
                self.axs[0].axvline(x=last_end, color="#cccccc", linestyle="-", linewidth=0.5, zorder=-1)
                break

        if fractions_as_ticks:
            secax = self.axs[0].secondary_xaxis('top')
            secax.set_xticks(tick_positions)
            secax.set_xticklabels(tick_labels, fontsize=6, rotation=90)
            secax.tick_params(axis='x', length=5)

            # Apply horizontal shift to each label
            for label, pos in zip(secax.xaxis.get_ticklabels(), tick_positions):
                if label.get_text():  # Only shift labels that are not empty
                    label.set_x(pos)
                    label.set_ha('center')


    @staticmethod
    def fraction_name_short(fraction_name):
        try:
            split = fraction_name.split('.')
            return f"{split[1]}{split[2]}"
        except (IndexError, AttributeError):
            return fraction_name

    def ac(self, run_indices=None, wavelengths=None, show_legend=True, conc_a=0, conc_b=None, unit=None,
           component_b=None):
        if run_indices is None:
            run_indices = self.default_run_indices

        self.uv(wavelengths=wavelengths, run_indices=run_indices)

        if len(run_indices) == 1:
            self.add_fractions(run_indices=run_indices)
            if conc_a is not None and conc_b is not None:
                self.add_concentration(run_index=run_indices[0], conc_a=conc_a, conc_b=conc_b, unit=unit,
                                       component_b=component_b)
            else:
                self.add_gradient(run_indices=run_indices)

        if show_legend:
            self.legend()

    def resize(self, size=None):
        if self.allow_resize:
            for fig in self.figs:
                fig.set_size_inches(size[0], size[1], forward=True)
        else:
            print(f"resize({size}) ignored.")

    def gel(self, wavelengths=None, run_indices=None, fraction_ranges=None):
        if run_indices is None:
            run_indices = self.default_run_indices
        if len(run_indices) == 1:
            self.add_fractions(run_indices=run_indices, fractions=fraction_ranges)
        self.uv(wavelengths=wavelengths, run_indices=run_indices)

        cm_to_inches = 1 / 2.54
        self.resize((15.9 * cm_to_inches, 4 * cm_to_inches))

        self.axs[0].tick_params(axis='x', which='both', bottom=False, top=False, labelbottom=False)
        self.axs[0].set_xlabel('')

        self.axs[0].set_ylabel(f'A / mAU')

        return plt