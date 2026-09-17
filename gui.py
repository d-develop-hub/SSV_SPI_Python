"""module 'gui.py'
:Date       2026/4/15
:Summary    tkinter GUI definition module
:概要       tkinter GUIを定義するモジュール。
"""
import math

import tkinter as tk
from tkinter import ttk
from tkinter import scrolledtext
from tkinter import messagebox
from tkinter import filedialog

class App_GUI :
    """class 'App_GUI'
    :Summary   Defines the tkinter GUI and functions to read and update GUI values.
    :概要      tkinter GUIと、GUIの値の読み書きを行う関数を定義するクラス。
    :Function
          __init__
          update_start_btn_state
          _change_spi_speed
          _frame_start
          _frame_stop
          _readcmd
          _writecmd
          validate_integer
          update_start_pix_limit
          update_combo_fps
          update_color_range_limit
          clamp_spin_start_pix
          _reload_status
          update_status_labels
          update_csv_gui_state
          select_csv_path
          show_save_warning
          start_csv_save
          get_color_range_values
          clamp_color_max
          clamp_color_min
          append_log
    :
    """

    MAX_LOG_LINES = 10   # number of log area max lines
    
    #MARK: __init__
    def __init__(self, root, transfer_value):
        """function '__init__'
        :Summary    Initializes GUI and variables, get 'transfer_value' function from main.py
        :概要       GUIとGUI用変数を定義、初期化し、'transfer_value'関数をmain.pyから受け取る
        :arg1       self
        :arg2       root 'tk.Tk'   root window of the tkinter application
        :arg3       transfer_value 'function'     callback function for sending GUI actions and values
        :return     None
        :exception  None
        """
        self.root = root
        root.minsize(300, 140)
        self.I_transfer_value = transfer_value    # Store the callback function from main.py

        # Define shared font size for large labels and buttons
        style = ttk.Style()
        style.configure("Big.TLabel", font=("", 30))
        style.configure("Big.TButton", font=("", 20))
        
        root.rowconfigure(0, weight=1, minsize=140)    # Prevent frame_maincmd from shrinking too small
        root.rowconfigure(1, weight=1, minsize=0)    # Prevent frame_maincmd from shrinking too small
        root.rowconfigure(2, weight=1, minsize=0)
        root.rowconfigure(3, weight=1, minsize=0)

        root.columnconfigure(0, weight=1, minsize=0)
        root.columnconfigure(1, weight=1, minsize=0)
        root.columnconfigure(2, weight=1, minsize=0)

        #######################################################
        # MAIN FRAME
        #######################################################  
        #region frame_maincmd
        frame_maincmd = ttk.Frame(root)
        frame_maincmd.grid(row=0, column=0, columnspan=3, sticky="nsew")

        frame_maincmd.rowconfigure(0, weight=1)
        frame_maincmd.rowconfigure(1, weight=1)
        frame_maincmd.rowconfigure(2, weight=0)

        frame_maincmd.columnconfigure(0, weight=1)
        frame_maincmd.columnconfigure(1, weight=1)
        frame_maincmd.columnconfigure(2, weight=1)
        frame_maincmd.columnconfigure(3, weight=1)
        frame_maincmd.columnconfigure(4, weight=1)
        frame_maincmd.columnconfigure(5, weight=1)

        #######################################################
        # ELAPSED TIME
        #######################################################
        self.lbl_elapsed_time = ttk.Label(
             frame_maincmd,
             text="Time Count",
             style="Big.TLabel",
        )
        self.lbl_elapsed_time.grid(row=0, column=0, sticky="nsew")

        self.lbl_time_var = tk.StringVar(value="00:00:00")
        self.lbl_time = ttk.Label(
             frame_maincmd,
             textvariable=self.lbl_time_var,
             style="Big.TLabel",
             anchor="e",
        )
        self.lbl_time.grid(row=0, column=1, sticky="nsew")

        #######################################################
        # FRAME COUNT
        #######################################################
        self.lbl_frame_cnt = ttk.Label(
             frame_maincmd,
             text="Frame Count",
             style="Big.TLabel"
        )
        self.lbl_frame_cnt.grid(row=1, column=0, sticky="nsew")

        self.lbl_framecnt_var = tk.IntVar(value=000)
        self.lbl_framecnt = ttk.Label(
             frame_maincmd,
             textvariable=self.lbl_framecnt_var,
             style="Big.TLabel",
             anchor="e",
        )
        self.lbl_framecnt.grid(row=1, column=1, sticky="nsew")

        ####################################################### 
        # SPI FREQUENCY SETTING
        #######################################################
        self.lbl_spi_speed = ttk.Label(
             frame_maincmd,
             text="SPI Speed",
             anchor="center",
        )
        self.lbl_spi_speed.grid(row=0, column=3, sticky="nsew")

        self.spi_speed_var = tk.StringVar(value="5 MHz")
        self.combo_spi_speed = ttk.Combobox(
             frame_maincmd,
             values=["100 kHz", "500 kHz", "1 MHz", "3 MHz", "5 MHz"],
             textvariable=self.spi_speed_var,
             font=("", 20),
             justify="right",
             width=8,
             state="readonly",
        )
        self.combo_spi_speed.grid(row=0, column=4, sticky="nsew")

        self.combo_spi_speed.bind("<<ComboboxSelected>>", self._change_spi_speed)

        #######################################################
        # CSV SETTING
        #######################################################
        self.csv_path_var = tk.StringVar(value="")

        self.lbl_csv_path = ttk.Label(
             frame_maincmd,
             textvariable=self.csv_path_var,
             anchor="e",
        )
        self.lbl_csv_path.grid(row=2, column=0, columnspan=6, sticky="nsew")

        self.btn_csv_path = ttk.Button(
             frame_maincmd,
             text="CSV Path",
             command=self.select_csv_path,
        )
        self.btn_csv_path.grid(row=1, column=3, sticky="nsew")

        self.csv_save_var = tk.BooleanVar(value=False)
        self.btn_csv_save = tk.Checkbutton(
             frame_maincmd,
             text="CSV Save OFF",
             variable=self.csv_save_var,
             indicatoron=False,
             command=self.start_csv_save,
             font=("", 20)
        )
        self.btn_csv_save.grid(row=1, column=4, sticky="nsew")
        
        #######################################################
        # FRAME GET CONTINUOUS
        #######################################################
        self.btn_start = ttk.Button(
            frame_maincmd,
            text="START",
            style="Big.TButton",
            command=lambda:self._frame_start("READCMD_FRAME"),
            state="normal",
        )
        self.btn_start.grid(row=0, column=5, sticky="nsew")

        self.btn_stop = ttk.Button(
            frame_maincmd,
            text="STOP",
            style="Big.TButton",
            command=lambda:self._frame_stop(""),
            state="normal",
        )
        self.btn_stop.grid(row=1, column=5, sticky="nsew")
        #endregion

        #######################################################
        # HEATMAP CALC_VAL
        #######################################################  
        #region frame_calc_val
        frame_calc_val = ttk.Frame(root)
        frame_calc_val.grid(row=1, column=0, columnspan=2, sticky="nsew")

        frame_calc_val.rowconfigure(0, weight=1)
        frame_calc_val.rowconfigure(1, weight=1)

        frame_calc_val.columnconfigure(0, weight=1)
        frame_calc_val.columnconfigure(1, weight=1)
        frame_calc_val.columnconfigure(2, weight=0)
        frame_calc_val.columnconfigure(3, weight=1)
        frame_calc_val.columnconfigure(4, weight=1)
        frame_calc_val.columnconfigure(5, weight=0)

        self.lbl_calc_max = ttk.Label(
             frame_calc_val,
             text="Calculated max temp",
        )
        self.lbl_calc_max.grid(row=0, column=0, sticky="nsew")

        self.lbl_calc_min = ttk.Label(
             frame_calc_val,
             text="Calculated min temp",
        )
        self.lbl_calc_min.grid(row=1, column=0, sticky="nsew")

        self.lbl_calc_diff = ttk.Label(
             frame_calc_val,
             text="Calculated diff temp",
        )
        self.lbl_calc_diff.grid(row=0, column=3, sticky="nsew")

        self.lbl_calc_ave = ttk.Label(
             frame_calc_val,
             text="Calculated average temp",
        )
        self.lbl_calc_ave.grid(row=1, column=3, sticky="nsew")
        ################################################################
        self.str_calc_max_var = tk.StringVar(value="---")
        self.lbl_calc_max_var = ttk.Label(
            frame_calc_val,
            textvariable=self.str_calc_max_var,
            anchor="e",
        )
        self.lbl_calc_max_var.grid(row=0, column=1, sticky="nsew")

        self.str_calc_min_var = tk.StringVar(value="---")
        self.lbl_calc_min_var = ttk.Label(
            frame_calc_val,
            textvariable=self.str_calc_min_var,
            anchor="e",
        )
        self.lbl_calc_min_var.grid(row=1, column=1, sticky="nsew")

        self.str_calc_diff_var = tk.StringVar(value="---")
        self.lbl_calc_diff_var = ttk.Label(
            frame_calc_val,
            textvariable=self.str_calc_diff_var,
            anchor="e",
        )
        self.lbl_calc_diff_var.grid(row=0, column=4, sticky="nsew")

        self.str_calc_average_var = tk.StringVar(value="---")
        self.lbl_calc_average_var = ttk.Label(
            frame_calc_val,
            textvariable=self.str_calc_average_var,
            anchor="e",
        )
        self.lbl_calc_average_var.grid(row=1, column=4, sticky="nsew")
        ################################################################
        self.lbl_calc_max_c = ttk.Label(
            frame_calc_val,
            text="℃",
            anchor="w",
        )
        self.lbl_calc_max_c.grid(row=0, column=2, sticky="nsew")

        self.lbl_calc_min_c = ttk.Label(
                    frame_calc_val,
                    text="℃",
                    anchor="w",
                )
        self.lbl_calc_min_c.grid(row=1, column=2, sticky="nsew")

        self.lbl_calc_diff_c = ttk.Label(
            frame_calc_val,
            text="℃",
            anchor="w",
        )
        self.lbl_calc_diff_c.grid(row=0, column=5, sticky="nsew")

        self.lbl_calc_ave_c = ttk.Label(
                    frame_calc_val,
                    text="℃",
                    anchor="w",
                )
        self.lbl_calc_ave_c.grid(row=1, column=5, sticky="nsew")

        #endregion

        #######################################################

        #######################################################
        # HEATMAP SPINBOX COLOR RANGE
        #######################################################  
        #region frame_color_range
        frame_color_range = ttk.Frame(root)
        frame_color_range.grid(row=1, column=2, columnspan=1, sticky="nsew")

        frame_color_range.rowconfigure(0, weight=1)
        frame_color_range.rowconfigure(1, weight=1)

        frame_color_range.columnconfigure(0, weight=0)
        frame_color_range.columnconfigure(1, weight=1)

        #######################################################
        # HEAT MAP COLOR RANGE SPINBOX
        #######################################################
        # 描画に使う確定済みの数値。入力欄の編集中も、この値を維持する。
        self.color_max_limit = 380.0
        self.color_max_value = 40.0
        self.color_min_value = 15.0

        # 入力欄の文字列。編集中の空欄などを許容し、確定時に検証して上の数値へ反映する。
        self.color_max_var = tk.StringVar(value=f"{self.color_max_value:.1f}")
        self.color_min_var = tk.StringVar(value=f"{self.color_min_value:.1f}")
        
        self.lbl_color_max = ttk.Label(
             frame_color_range,
             text="heatmap max temp(℃)",
        )
        self.lbl_color_max.grid(row=0, column=0, sticky="nsew")

        self.spin_color_max = ttk.Spinbox(
          frame_color_range,
          from_=-20.0,
          to=self.color_max_limit,
          increment=0.1,
          textvariable=self.color_max_var,
          command=self.clamp_color_max,
          )
        self.spin_color_max.grid(row=0, column=1, sticky="nsew")

        self.lbl_color_min = ttk.Label(
             frame_color_range,
             text="heatmap min temp(℃)",
        )
        self.lbl_color_min.grid(row=1, column=0, sticky="nsew")

        self.spin_color_min = ttk.Spinbox(
               frame_color_range,
               from_=-20.0,
               to=380.0,
               increment=0.1,
               textvariable=self.color_min_var,
               command=self.clamp_color_min,
               )
        self.spin_color_min.grid(row=1, column=1, sticky="nsew")

        self.spin_color_max.bind("<Return>", self.clamp_color_max)
        self.spin_color_max.bind("<FocusOut>", self.clamp_color_max)

        self.spin_color_min.bind("<Return>", self.clamp_color_min)
        self.spin_color_min.bind("<FocusOut>", self.clamp_color_min)
        
        #endregion

        #######################################################
        # SENSOR STATUS FRAME
        #######################################################  
        #region frame_status
        frame_status = ttk.Frame(root)
        frame_status.grid(row=2, column=0, sticky="nsew")

        frame_status.rowconfigure(0, weight=1)
        frame_status.rowconfigure(1, weight=1)
        frame_status.rowconfigure(2, weight=1)
        frame_status.rowconfigure(3, weight=1)
        frame_status.rowconfigure(4, weight=1)
        frame_status.rowconfigure(5, weight=1)
        frame_status.rowconfigure(6, weight=0)

        frame_status.columnconfigure(0, weight=1)
        frame_status.columnconfigure(1, weight=1)
        frame_status.columnconfigure(2, weight=0)
        frame_status.columnconfigure(3, weight=1)
        frame_status.columnconfigure(4, weight=0)

        #region column=0
        self.lbl_max_txt = ttk.Label(
            frame_status,
            text="Max:",
            anchor="w",
        )
        self.lbl_max_txt.grid(row=0, column=0, sticky="nsew")

        self.lbl_min_txt = ttk.Label(
            frame_status,
            text="Min:",
            anchor="w",
        )
        self.lbl_min_txt.grid(row=1, column=0, sticky="nsew")

        self.lbl_diff_txt = ttk.Label(
            frame_status,
            text="Max/Min from sensor.\nUpdate by Reload Status.",
            anchor="w",
        )
        self.lbl_diff_txt.grid(row=2, column=0, rowspan=2, columnspan=2, sticky="nsew")



        self.lbl_tamb_txt = ttk.Label(
            frame_status,
            text="Ambient:",
            anchor="w",
        )
        self.lbl_tamb_txt.grid(row=4, column=0, sticky="nsew")

        self.lbl_emi_txt = ttk.Label(
            frame_status,
            text="Emission:",
            anchor="w",
        )
        self.lbl_emi_txt.grid(row=5, column=0, sticky="nsew")

        #######################################################
        # TIPS
        #######################################################
        self.lbl_readcmd_tips = ttk.Label(
             frame_status,
             text="Read Buttons don't update status area.",
             anchor="center",
        )
        self.lbl_readcmd_tips.grid(row=6, column=0, columnspan=5, sticky="nsew")
        #endregion

        #region column=1
        self.str_max_var = tk.StringVar(value="---")
        self.lbl_max_var = ttk.Label(
            frame_status,
            textvariable=self.str_max_var,
            anchor="e",
        )
        self.lbl_max_var.grid(row=0, column=1, sticky="nsew")

        self.str_min_var = tk.StringVar(value="---")
        self.lbl_min_var = ttk.Label(
            frame_status,
            textvariable=self.str_min_var,
            anchor="e",
        )
        self.lbl_min_var.grid(row=1, column=1, sticky="nsew")

        self.str_tamb_var = tk.StringVar(value="---")
        self.lbl_tamb_var = ttk.Label(
            frame_status,
            textvariable=self.str_tamb_var,
            anchor="e",
        )
        self.lbl_tamb_var.grid(row=4, column=1, sticky="nsew")

        self.str_emi_var = tk.StringVar(value="---")
        self.lbl_emi_var = ttk.Label(
            frame_status,
            textvariable=self.str_emi_var,
            anchor="e",
        )
        self.lbl_emi_var.grid(row=5, column=1, sticky="nsew")
        #endregion

        #region column=2
        self.lbl_max_c = ttk.Label(
            frame_status,
            text="℃",
            anchor="w",
        )
        self.lbl_max_c.grid(row=0, column=2, sticky="nsew")

        self.lbl_min_c = ttk.Label(
            frame_status,
            text="℃",
            anchor="w",
        )
        self.lbl_min_c.grid(row=1, column=2, sticky="nsew")

        self.lbl_tamb_c = ttk.Label(
            frame_status,
            text="℃",
            anchor="w",
        )
        self.lbl_tamb_c.grid(row=4, column=2, sticky="nsew")
        #endregion

        #region column=3
        self.lbl_type_txt = ttk.Label(
             frame_status,
             text=" Type:",
             anchor="w",
        )
        self.lbl_type_txt.grid(row=0, column=3, sticky="nsew")
        
        self.lbl_fps_txt = ttk.Label(
            frame_status,
            text=" FPS:",
            anchor="w"
        )
        self.lbl_fps_txt.grid(row=1, column=3, sticky="nsew")

        self.lbl_fwver_txt = ttk.Label(
             frame_status,
             text=" FW ver:",
             anchor="w",
        )
        self.lbl_fwver_txt.grid(row=2, column=3, sticky="nsew")

        self.lbl_table_txt = ttk.Label(
             frame_status,
             text=" Sensor table:",
             anchor="w",
        )
        self.lbl_table_txt.grid(row=3, column=3, sticky="nsew")
        
        self.lbl_id_txt = ttk.Label(
             frame_status,
             text=" Device ID:",
             anchor="w"
        )
        self.lbl_id_txt.grid(row=4, column=3, sticky="nsew")

        #######################################################
        # STATUS RELOAD BUTTON
        #######################################################
        self.btn_reload = ttk.Button(
             frame_status,
             text="Reload Status",
             command=self._reload_status,
        )
        self.btn_reload.grid(row=5, column=3, columnspan=2, sticky="nsew")
        #endregion

        #region column=4
        self.str_type_var = tk.StringVar(value="---")
        self.lbl_type_var = ttk.Label(
             frame_status,
             textvariable=self.str_type_var,
             anchor="e",
        )
        self.lbl_type_var.grid(row=0, column=4, sticky="nsew")

        self.str_fps_var = tk.StringVar(value="---")
        self.lbl_fps_var = ttk.Label(
            frame_status,
            textvariable=self.str_fps_var,
            anchor="e",
        )
        self.lbl_fps_var.grid(row=1, column=4, sticky="nsew")

        self.str_fwver_var = tk.StringVar(value="---")
        self.lbl_fwver_var = ttk.Label(
             frame_status,
             textvariable=self.str_fwver_var,
             anchor="e",
        )
        self.lbl_fwver_var.grid(row=2, column=4, sticky="nsew")

        self.str_table_var = tk.StringVar(value="---")
        self.lbl_table_var = ttk.Label(
             frame_status,
             textvariable=self.str_table_var,
             anchor="e",
        )
        self.lbl_table_var.grid(row=3, column=4, sticky="nsew")

        self.str_id_var = tk.StringVar(value="---")
        self.lbl_id_var = ttk.Label(
             frame_status,
             textvariable=self.str_id_var,
             anchor="e",
        )
        self.lbl_id_var.grid(row=4, column=4, sticky="nsew")
        #endregion       
        #endregion

        #######################################################
        # READ COMMAND FRAME
        #######################################################  
        #region frame_readcmd
        frame_readcmd = ttk.Frame(root)
        frame_readcmd.grid(row=2, column=1, sticky="nsew")

        frame_readcmd.rowconfigure(0, weight=1)
        frame_readcmd.rowconfigure(1, weight=1)
        frame_readcmd.rowconfigure(2, weight=1)
        frame_readcmd.rowconfigure(3, weight=1)
        frame_readcmd.rowconfigure(4, weight=1)
        frame_readcmd.rowconfigure(5, weight=1)
        frame_readcmd.rowconfigure(6, weight=1)
        frame_readcmd.rowconfigure(7, weight=1)

        frame_readcmd.columnconfigure(0, weight=1)
        frame_readcmd.columnconfigure(1, weight=1)

        #######################################################
        # READ COMMAND
        #######################################################
        btn_read_tmax = ttk.Button(
            frame_readcmd,
            text="Read Tmax",
            command=lambda: self._readcmd("READCMD_TMAX")
        )
        btn_read_tmax.grid(row=0, column=0, sticky="nsew")

        btn_read_tmin = ttk.Button(
            frame_readcmd,
            text="Read Tmin",
            command=lambda: self._readcmd("READCMD_TMIN")
        )
        btn_read_tmin.grid(row=1, column=0, sticky="nsew")

        btn_read_tamb = ttk.Button(
            frame_readcmd,
            text="Read Tambient",
            command=lambda: self._readcmd("READCMD_TAMB")
        )
        btn_read_tamb.grid(row=2, column=0, sticky="nsew")

        btn_read_ver = ttk.Button(
            frame_readcmd,
            text="Read FW Version",
            command=lambda: self._readcmd("READCMD_VER")
        )
        btn_read_ver.grid(row=3, column=0, sticky="nsew")

        btn_read_id = ttk.Button(
            frame_readcmd,
            text="Read Device ID",
            command=lambda: self._readcmd("READCMD_ID")
        )
        btn_read_id.grid(row=4, column=0, rowspan=2, sticky="nsew")

        btn_read_type = ttk.Button(
            frame_readcmd,
            text="Read Sensor Type",
            command=lambda: self._readcmd("READCMD_TYPE")
        )
        btn_read_type.grid(row=6, column=0, rowspan=2, sticky="nsew")

        btn_read_status = ttk.Button(
            frame_readcmd,
            text="Read STATUS",
            command=lambda: self._readcmd("READCMD_STATUS")
        )
        btn_read_status.grid(row=0, column=1, rowspan=2, sticky="nsew")

        btn_read_frame = ttk.Button(
            frame_readcmd,
            text="Read FRAME",
            command=lambda: self._readcmd("READCMD_FRAME")
        )
        btn_read_frame.grid(row=2, column=1, sticky="nsew")

        btn_read_emi = ttk.Button(
            frame_readcmd,
            text="Read EMI",
            command=lambda: self._readcmd("READCMD_EMI")
        )
        btn_read_emi.grid(row=3, column=1, sticky="nsew")

        btn_read_relay_th = ttk.Button(
            frame_readcmd,
            text="Read Relay Threshold",
            command=lambda: self._readcmd("READCMD_RELAY_TH")
        )
        btn_read_relay_th.grid(row=4, column=1, rowspan=2, sticky="nsew")

        btn_read_ana_out = ttk.Button(
            frame_readcmd,
            text="Read Analog Setting",
            command=lambda: self._readcmd("READCMD_ANA_OUT")
        )
        btn_read_ana_out.grid(row=6, column=1, rowspan=2, sticky="nsew")
        #endregion

        #######################################################
        # WRITE COMMAND FRAME
        #######################################################  
        #region frame_writecmd
        frame_writecmd = ttk.Frame(root)
        frame_writecmd.grid(row=2, column=2, sticky="nsew")

        frame_writecmd.rowconfigure(0, weight=1)
        frame_writecmd.rowconfigure(1, weight=1)
        frame_writecmd.rowconfigure(2, weight=1)
        frame_writecmd.rowconfigure(3, weight=1)
        frame_writecmd.rowconfigure(4, weight=1)
        frame_writecmd.rowconfigure(5, weight=1)
        frame_writecmd.rowconfigure(6, weight=1)
        frame_writecmd.rowconfigure(7, weight=1)

        frame_writecmd.columnconfigure(0, weight=1)
        frame_writecmd.columnconfigure(1, weight=1)
        frame_writecmd.columnconfigure(2, weight=1)

        #######################################################
        # WRITE COMMAND
        #######################################################
        self.lbl_average = ttk.Label(
            frame_writecmd,
            text="Moving Average",
            anchor="e"
        )
        self.lbl_average.grid(row=0, column=0, sticky="nsew")

        self.average_var = tk.StringVar(value="100 %")
        self.combo_average = ttk.Combobox(
            frame_writecmd,
            values=["40 %", "60 %", "80 %", "100 %"],
            textvariable=self.average_var,
            justify="right",
            state="readonly",
        )
        self.combo_average.grid(row=0, column=1, sticky="nsew")

        self.lbl_fps = ttk.Label(
            frame_writecmd,
            text="FPS",
            anchor="e",
        )
        self.lbl_fps.grid(row=1, column=0, sticky="nsew")

        self.fps_var = tk.StringVar(value="2 FPS")
        self.fps_combo = ttk.Combobox(
            frame_writecmd,
            values=["1 FPS", "2 FPS", "4 FPS", "8 FPS", "16 FPS"],
            textvariable=self.fps_var,
            justify="right",
            state="readonly"
        )
        self.fps_combo.grid(row=1, column=1, sticky="nsew")

        lbl_running = ttk.Label(
            frame_writecmd,
            text="Sensor Running",
            anchor="e",
        )
        lbl_running.grid(row=2, column=0, sticky="nsew")

        self.running_var = tk.StringVar(value="ON")
        combo_running = ttk.Combobox(
            frame_writecmd,
            values=["ON", "OFF"],
            textvariable=self.running_var,
            justify="right",
            state="readonly"
        )
        combo_running.grid(row=2, column=1, sticky="nsew")

        btn_config = ttk.Button(
            frame_writecmd,
            text="Set Average, FPS, Run",
            command=lambda:self._writecmd("WRITECMD_CONFIG")
        )
        btn_config.grid(row=0, column=2, rowspan=3, sticky="nsew")

        #######################################################
        # START PIXEL SETTING
        #######################################################
        self.PIX_MIN_6040 = 0      # Default start-pixel range for the 60x40 sensor
        self.PIX_MAX_6040 = 2399
        
        self.lbl_start_pix = ttk.Label(
             frame_writecmd,
             text="Start Frame",
             anchor="e"
        )
        self.lbl_start_pix.grid(row=3, column=0, sticky="nsew")

        self.start_pix_var = tk.StringVar(value=self.PIX_MIN_6040)

        # Register the Spinbox validation callback function
        validate_cmd_int = root.register(self.validate_integer) 

        self.spin_start_pix = ttk.Spinbox(
            frame_writecmd,
            from_=self.PIX_MIN_6040,
            to=self.PIX_MAX_6040,
            wrap=True,
            textvariable=self.start_pix_var,
            justify="right",
            increment=1,
            validate="key",
            validatecommand=(validate_cmd_int, "%P")    
        )      # "%P" means "passes the new Spinbox value to validation funtion"
        self.spin_start_pix.grid(row=3, column=1, sticky="nsew")

        # Clamp the value when editing finishes
        self.spin_start_pix.bind("<FocusOut>", self.clamp_spin_start_pix)
        self.spin_start_pix.bind("<Return>", self.clamp_spin_start_pix)

        self.btn_start_pix = ttk.Button(
            frame_writecmd,
            text="Set Start Pixel",
            command=lambda:self._writecmd("WRITECMD_START_PIXEL")
        )
        self.btn_start_pix.grid(row=3, column=2, sticky="nsew")

        #######################################################
        # EMISSION SETTING
        #######################################################
        self.EMI_MIN = 0.01   # Valid input range for the emission setting
        self.EMI_MAX = 1.2

        self.lbl_emi = ttk.Label(
             frame_writecmd,
             text="Emission",
             anchor="e"
        )
        self.lbl_emi.grid(row=4, column=0, sticky="nsew")

        self.emi_var = tk.StringVar(value=1.00)
        
        self.spin_emi = ttk.Spinbox(
            frame_writecmd,
            from_=self.EMI_MIN,
            to=self.EMI_MAX,
            wrap=True,
            textvariable=self.emi_var,
            justify="right",
            increment=0.01,
        )
        self.spin_emi.grid(row=4, column=1, sticky="nsew")

        btn_emi = ttk.Button(
            frame_writecmd,
            text="Set Emission",
            command=lambda:self._writecmd("WRITECMD_EMI")
        )
        btn_emi.grid(row=4, column=2, sticky="nsew")

        #######################################################
        # RELAY SETTING
        #######################################################
        self.RELAY_TH_MIN = -99.9  # Valid input range for the relay threshold setting
        self.RELAY_TH_MAX = 999.9

        self.lbl_relay_th = ttk.Label(
             frame_writecmd,
             text="Relay Threshold(℃)",
             anchor="e"
        )
        self.lbl_relay_th.grid(row=5, column=0, sticky="nsew")

        self.lbl_relay_pole = ttk.Label(
             frame_writecmd,
             text="Relay Pole Mode",
             anchor="e"
        )
        self.lbl_relay_pole.grid(row=6, column=0, sticky="nsew")

        self.relay_th_var = tk.StringVar(value=0)
        
        self.spin_relay_th = ttk.Spinbox(
            frame_writecmd,
            from_=self.RELAY_TH_MIN,
            to=self.RELAY_TH_MAX,
            wrap=True,
            textvariable=self.relay_th_var,
            justify="right",
            increment=0.1,
        )
        self.spin_relay_th.grid(row=5, column=1, sticky="nsew")

        self.relay_pole_var = tk.StringVar(value="ON over Threshold")
        combo_relay_th = ttk.Combobox(
            frame_writecmd,
            values=["ON over Threshold", "ON under Threshold", "OFF always"],
            textvariable=self.relay_pole_var,
            justify="right",
            state="readonly"
        )
        combo_relay_th.grid(row=6, column=1, sticky="nsew")

        btn_relay_th = ttk.Button(
            frame_writecmd,
            text="Set Relay Threshold",
            command=lambda:self._writecmd("WRITECMD_RELAY_TH")
        )
        btn_relay_th.grid(row=5, column=2, rowspan=2, sticky="nsew")

        #######################################################
        # ANALOG OUTPUT SETTING
        #######################################################
        self.lbl_ana_out = ttk.Label(
             frame_writecmd,
             text="Analog Out Mode",
             anchor="e"
        )
        self.lbl_ana_out.grid(row=7, column=0, sticky="nsew")

        self.ana_out_var = tk.IntVar(value=0)
        btn_ana_out_high = ttk.Radiobutton(
             frame_writecmd,
             text="Analog Out MAX Temp",
             variable=self.ana_out_var,
             value=0,
             command=lambda:self._writecmd("WRITECMD_ANA_OUT")
        )
        btn_ana_out_high.grid(row=7, column=1, sticky="nsew")

        btn_ana_out_low = ttk.Radiobutton(
             frame_writecmd,
             text="Analog Out MIN Temp",
             variable=self.ana_out_var,
             value=1,
             command=lambda:self._writecmd("WRITECMD_ANA_OUT")
        )
        btn_ana_out_low.grid(row=7, column=2, sticky="nsew")

        #endregion

        #######################################################
        # LOG FRAME
        #######################################################  
        #region frame_log
        frame_log = ttk.Frame(root)
        frame_log.grid(row=3, column=0, columnspan=3, sticky="nsew")

        frame_log.rowconfigure(0, weight=0)
        frame_log.columnconfigure(0, weight=1)
        
        #######################################################
        # SCROLL LOG
        #######################################################
        self.scrolled_log = scrolledtext.ScrolledText(
             frame_log,
             height=10,
             wrap=tk.WORD,
             state=tk.DISABLED,
             font=("Noto Sans Mono", 10),
             undo=False,
             autoseparators=False,
        )
        self.scrolled_log.grid(row=0, column=0, sticky="nsew")

        #endregion
    #END __init__


    #######################################################
    # CORE FUNCTIONS
    #######################################################
    #region core func
    def update_start_btn_state(self, is_running):
         """function 'update_start_btn_state'
         :Summary    Enables or disables the START button based on whether the frame is running.
         :概要       フレームが動作中かどうかに応じて、START ボタンを有効化または無効化する。
         :arg1       self
         :arg2       is_running  'bool'  True while the frame is running
         :return     None
         :exception  None
         :Called by handle_transfer(), update_frame(), and cleanup_and_exit() in main.py
         """
         if is_running == True:
              self.btn_start.config(state="disabled")
         else:
              self.btn_start.config(state="normal")
    
    def _change_spi_speed(self, event=None):
         """function '_change_spi_speed'
         :Summary    Sends the selected SPI speed value to the main process.
         :概要       選択された SPI 速度の値を main プロセスへ送る。
         :arg1       self
         :arg2       event  'tk.Event | None'  event data from the SPI speed Combobox
         :return     None
         :exception  None
         :Called by the SPI speed Combobox selection event
         """
         action = "CHANGE_SPI_SPEED"
         payload = {
              "spi_speed": self.spi_speed_var.get(),
         }
         self.I_transfer_value(action, payload)   # Sends to main.py

    def _frame_start(self, dict_key):
        """function '_frame_start'
        :Summary    Sends a frame start request, start pixel, and CSV settings to the main process.
        :概要       フレーム開始要求、開始ピクセル、CSV 設定を main プロセスへ送る。
        :arg1       self
        :arg2       dict_key  'str'  command key for frame reading
        :return     None
        :exception  None
        :Called by the START button
        """
        action = "FRAME_START"
        payload = {
             "key": "",
             "start_pixel": self.start_pix_var.get(),
             "csv_save_enabled": self.csv_save_var.get(),
             "csv_path": self.csv_path_var.get()
        }
        self.I_transfer_value(action, payload)    # Sends to main.py

    def _frame_stop(self, dict_key):
        """function '_frame_stop'
        :Summary    Sends a frame stop request to the main process.
        :概要       フレーム停止要求を main プロセスへ送る。
        :arg1       self
        :arg2       dict_key  'str'  unused command key
        :return     None
        :exception  None
        :Called by the STOP button
        """
        action = "FRAME_STOP"
        payload = {
             "key": ""
        }
        self.I_transfer_value(action, payload)    # Sends to main.py

    def _readcmd(self, dict_key):
        """function '_readcmd'
        :Summary    Sends the selected read command key to the main process.
        :概要       選択された read command key を main プロセスへ送る。
        :arg1       self
        :arg2       dict_key  'str'  read command key
        :return     None
        :exception  None
        :Called by the read command buttons
        """
        action = "READCMD"
        payload = {
            "key": dict_key
        }
        self.I_transfer_value(action, payload)    # Sends to main.py

    def _writecmd(self, dict_key):
        """function '_writecmd'
        :Summary    Builds write command data from GUI values and sends it to the main process.
        :概要       GUI の値から write command 用データを組み立てて main プロセスへ送る。
        :arg1       self
        :arg2       dict_key  'str'  write command key
        :return     None
        :exception  None
        :Called by the write command buttons and related Radiobuttons
        """
        action = "WRITECMD"
        if dict_key == "WRITECMD_CONFIG":
            payload = {
                "key": dict_key,
                "average": self.average_var.get(),
                "fps": self.fps_var.get(),
                "running": self.running_var.get()
            }
        elif dict_key == "WRITECMD_START_PIXEL":
            payload = {
                "key": dict_key,
                "start_pixel": self.start_pix_var.get(),
            }
        elif dict_key == "WRITECMD_EMI":
             payload = {
                  "key": dict_key,
                  "emission": self.emi_var.get()
             }
        elif dict_key == "WRITECMD_RELAY_TH":
             payload = {
                  "key": dict_key,
                  "relay_th": self.relay_th_var.get(),
                  "relay_pole": self.relay_pole_var.get()
             }
        elif dict_key == "WRITECMD_ANA_OUT":
             payload = {
                  "key": dict_key,
                  "ana_out_bit": self.ana_out_var.get()
             }

        self.I_transfer_value(action, payload)    # Sends to main.py
     #endregion
    
    #######################################################
    # STATUS FUNCTIONS
    #######################################################
    #region status func
    def validate_integer(self, new_value):
            """function 'validate_integer'
            :Summary    Validates that the Spinbox input is an integer or an empty string.
            :概要       Spinbox への入力が整数または空文字列であることを検証する。
            :arg1       self
            :arg2       new_value  'str'  new input value from the Spinbox
            :return     'bool'     True if the input is valid, otherwise False
            :exception  None
            :Called by the start pixel Spinbox callback
            """
            if new_value == "":    # Empty input is treated as valid
                return True
            return new_value.isdigit()  # bool integer or not integer
    
    def update_start_pix_limit(self, sensor_type):
        """function 'update_start_pix_limit'
        :Summary    Updates the Spinbox limit for the start pixel according to the sensor type.
        :概要       センサ種別に応じて、開始ピクセル用 Spinbox の上限を更新する。
        :arg1       self
        :arg2       sensor_type  'str'  sensor type such as 60x40 or 80x64
        :return     None
        :exception  None
        :Called by  main() and handle_transfer("FRAME_START") in main.py
        """
        if sensor_type == "60x40":
            self.spin_start_pix.config(to=2399)
        elif sensor_type == "80x64":
            self.spin_start_pix.config(to=5119)

    def update_combo_fps(self, sensor_type):
         """function 'update_combo_fps'
         :Summary    Updates the FPS Combobox options according to the sensor type.
         :概要       センサ種別に応じて、FPS Combobox の選択肢を更新する。
         :arg1       self
         :arg2       sensor_type  'str'  sensor type such as 60x40 or 80x64
         :return     None
         :exception  None
         :Called by  main() and handle_transfer("FRAME_START") in main.py
         """
         if sensor_type == "80x64":
              self.fps_combo.config(values=("1 FPS", "2 FPS", "4 FPS", "8 FPS"))
              if self.fps_var.get() == "16 FPS":
                   self.fps_var.set("8 FPS")
         else:
              self.fps_combo.config(values=("1 FPS", "2 FPS", "4 FPS", "8 FPS", "16 FPS"))

    def update_color_range_limit(self, sensor_type):
        """function 'update_color_range_limit'
        :Summary    Updates the upper heatmap color limit according to the sensor type.
        :概要       センサ種別に応じて、熱画像の色分け上限を更新する。
        :arg1       self
        :arg2       sensor_type  'str'  sensor type such as 60x40 or 80x64
        :return     None
        :exception  None
        :Called by  main() and handle_transfer() in main.py
        """
        if sensor_type == "60x40":
            self.color_max_limit = 200.0
        elif sensor_type == "80x64":
            self.color_max_limit = 380.0
        else:
            return

        self.spin_color_max.config(to=self.color_max_limit)

        # Keep the lower value below the new upper limit when the sensor changes.
        if self.color_min_value >= self.color_max_limit:
            self.color_min_value = round(self.color_max_limit - 0.1, 1)
            self.color_min_var.set(f"{self.color_min_value:.1f}")

        # Keep the current upper value within the range supported by the sensor.
        if self.color_max_value > self.color_max_limit:
            self.color_max_value = self.color_max_limit
            self.color_max_var.set(f"{self.color_max_value:.1f}")
            
    def clamp_spin_start_pix(self, *args):
         """function 'clamp_spin_start_pix'
         :Summary    Clamps the start pixel Spinbox value to the valid range.
         :概要       開始ピクセル用 Spinbox の値を有効範囲内に収める。
         :arg1       self
         :arg2       args  'tuple'  event arguments from the Spinbox bindings
         :return     None
         :exception  None
         :Called by  the start pixel Spinbox <FocusOut> and <Return> events
         """
         str_start_pix = self.start_pix_var.get()

         spin_min = int(float(self.spin_start_pix.cget("from")))
         spin_max = int(float(self.spin_start_pix.cget("to")))

         if str_start_pix == "":
              self.start_pix_var.set(str(spin_min))    # clamp to min
              return
         
         int_start_pix = int(str_start_pix)
         if int_start_pix < spin_min:                  # under range
              self.start_pix_var.set(str(spin_min))    # clamp to min
         elif int_start_pix > spin_max:                # over range
              self.start_pix_var.set(str(spin_max))    # clamp to max

    def _reload_status(self):
         """function '_reload_status'
         :Summary    Requests the main process to reload the sensor status.
         :概要       センサ状態の再読込みを main プロセスに要求する。
         :arg1       self
         :return     None
         :exception  None
         :Called by  the Reload Status button command
         """
         action = "RELOAD_STATUS"
         payload = {
              "key": "",
         }
         self.I_transfer_value(action, payload)   # Sends to main.py

    def update_status_labels(self, app_state):
        """function 'update_status_labels'
        :Summary    Updates the status area labels from the current application state.
        :概要       現在のアプリケーション状態を使って、状態表示エリアのラベルを更新する。
        :arg1       self
        :arg2       app_state  'dict'  current application state for GUI update
        :return     None
        :exception  None
        :Called by  update_gui_status() and handle_transfer("RELOAD_STATUS") in main.py
        """
        # Extract nested dictionaries from app_state.
        sensor_info_static = app_state["sensor_info_static"]
        sensor_info_live = app_state["sensor_info_live"]
        frame_runtime = app_state["frame_runtime"]
        frame_info_calculated = app_state["frame_info_calculated"]

        # Get the sensor temperatures saved on START or Reload Status.
        sensor_max = sensor_info_live["max_temp_c"]
        sensor_min = sensor_info_live["min_temp_c"]

        # Convert the elapsed time into hours, minutes, and seconds.
        elapsed_time_s = int(frame_runtime["elapsed_time_s"])
        hour = elapsed_time_s // 3600
        minute = (elapsed_time_s % 3600) // 60
        second = elapsed_time_s % 60

        # Update labels
        self.lbl_time_var.set(f"{hour:02d}:{minute:02d}:{second:02d}")
        self.lbl_framecnt_var.set(frame_runtime["frame_count"])

        value = frame_info_calculated['max_temp_c']
        self.str_calc_max_var.set("---" if value is None else f"{value:.1f}")
        value = frame_info_calculated['min_temp_c']
        self.str_calc_min_var.set("---" if value is None else f"{value:.1f}")
        value = frame_info_calculated['mean_temp_c']
        self.str_calc_average_var.set("---" if value is None else f"{value:.1f}")
        value = frame_info_calculated['diff_temp_c']
        self.str_calc_diff_var.set("---" if value is None else f"{value:.1f}")

        value = frame_runtime['t_ambient_c']
        self.str_tamb_var.set("---" if value is None else f"{value:.1f}")

        value = sensor_info_live["fps_setting"]
        self.str_fps_var.set("---" if value is None else value)
        value = sensor_info_live['emi']
        self.str_emi_var.set("---" if value is None else f"{value:.3f}")
        self.str_max_var.set("---" if sensor_max is None else f"{sensor_max:.1f}")
        self.str_min_var.set("---" if sensor_min is None else f"{sensor_min:.1f}")

        value = sensor_info_static["sensor_type"]
        self.str_type_var.set("---" if value is None else value)
        value = sensor_info_static["fw_version"]
        self.str_fwver_var.set("---" if value is None else value)
        value = sensor_info_static["table_number"]
        self.str_table_var.set("---" if value is None else value)
        value = sensor_info_static["device_id"]
        self.str_id_var.set("---" if value is None else value)
    #endregion
    
    #######################################################
    # CSV FUNCTIONS
    #######################################################
    #region csv func
    def update_csv_gui_state(self, is_running):
         """function 'update_csv_gui_state'
         :Summary    Enables or disables the CSV controls based on whether the frame is running.
         :概要       フレームが動作中かどうかに応じて、CSV 関連の操作部を有効化または無効化する。
         :arg1       self
         :arg2       is_running  'bool'  True while the frame is running
         :return     None
         :exception  None
         :Called by  handle_transfer(), update_frame(), and cleanup_and_exit() in main.py
         """
         if is_running == True:
            self.btn_csv_path.config(state="disabled")
            self.btn_csv_save.config(state="disabled")
         else:
            self.btn_csv_path.config(state="normal")
            self.btn_csv_save.config(state="normal")
         
    def select_csv_path(self):
         """function 'select_csv_path'
         :Summary    Opens a file dialog and stores the selected CSV save path.
         :概要       ファイルダイアログを開き、選択された CSV 保存先パスを保持する。
         :arg1       self
         :return     None
         :exception  None
         :Called by  the CSV Path button command
         """
         csv_path = filedialog.asksaveasfilename(
              title="Select CSV Path",
              defaultextension=".csv",
              filetypes=[("CSV files", "*.csv")]
         )
         if csv_path == "":
              return
         
         self.csv_path_var.set(csv_path)

    def show_save_warning(self):
          """function 'show_save_warning'
          :Summary    Shows a warning dialog before CSV saving starts.
          :概要       CSV 保存開始前に警告ダイアログを表示する。
          :arg1       self
          :return     None
          :exception  None
          :Called by  start_csv_save()
          """
          if not messagebox.askokcancel(
               "CSV WARNING!",
               "CSV writing may damage storage.\n"
               "Using a USB flash drive is recommended.",
               icon="warning",
          ):
               return

    def start_csv_save(self):
         """function 'start_csv_save'
         :Summary    Checks the CSV save settings and updates the CSV save button state.
         :概要       CSV 保存設定を確認し、CSV 保存ボタンの状態を更新する。
         :arg1       self
         :return     None
         :exception  None
         :Called by  the CSV Save button command
         """
         if self.csv_save_var.get() == False:   # When the state changes from ON to OFF
              self.btn_csv_save.config(text="CSV Save OFF") # Restore the button text
              return

         csv_path = self.csv_path_var.get()

         if csv_path == "":
              messagebox.showwarning("WARNING", "Please select CSV save path.")
              self.csv_save_var.set(value=False)    # Reset flag to False
              self.btn_csv_save.config(text="CSV Save OFF") # Restore the button text
              return
         
         if not messagebox.askokcancel(         # bool messagebox if "cancel", return
                  "CSV WARNING!",
                  "CSV writing may damage the storage media.\n"
                  "Using a removable media is recommended.",
                  icon="warning",
             ):
                  self.csv_save_var.set(value=False)    # Reset flag to False
                  self.btn_csv_save.config(text="CSV Save OFF") # Restore the button text
                  return
         
         self.btn_csv_save.config(text="CSV Save ON")
         self.append_log(f"CSV_SAVE_ON path={csv_path}")
    #endregion

    #######################################################
    # HEATMAP COLOR RANGE FUNCTIONS
    #######################################################
    #region color range func
    def get_color_range_values(self):
        """function 'get_color_range_values'
        :Summary    Returns the committed heatmap color range values.
        :概要       ヒートマップの色分け範囲の確定値を返す。
        :arg1       self
        :return     'dict'     dictionary containing max_temp and min_temp
        :exception  None
        :Called by  update_frame() in main.py
        """
        return {
             "max_temp": self.color_max_value,
             "min_temp": self.color_min_value,
        }
         
    def clamp_color_max(self, _event=None):  
        """function 'clamp_color_max'
        :Summary    Validates and clamps the upper color limit, then commits the value.
        :概要       色分け上限の入力を検証・補正し、確定値と入力欄を更新する。
        :arg1       self
        :arg2       _event  Tkinter event or None
        :return     None
        :exception  None
        :Called by  Spinbox command, <Return>, and <FocusOut>
        """
        try:
            max_temp = float(self.color_max_var.get())  # Read the input text as a number
        except ValueError:                              # reject invalid input (empty, char)
            max_temp = self.color_max_value             # Rollback to previous value

        # NaNや無限大は受け付けず、前回の確定値に戻す。
        if not math.isfinite(max_temp):                 # invailed value (NaN, infinite)
            max_temp = self.color_max_value             # Rollback to previous value

        max_temp = round(max_temp, 1)                   # Round the upper limit to one decimal place.

        # 下限の確定値より0.1℃以上高く、センサ種別ごとの上限以下に収める。
        min_allowed = round(self.color_min_value + 0.1, 1)
        max_temp = min(self.color_max_limit, max(min_allowed, max_temp))

        self.color_max_value = max_temp
        self.color_max_var.set(f"{max_temp:.1f}")

    def clamp_color_min(self, _event=None): 
        """function 'clamp_color_min'
        :Summary    Clamps the minimum color value to stay lower than the maximum color value.
        :概要       色分け最小値が色分け最大値より小さい状態を保つように補正する。
        :arg1       self
        :arg2       _event  Tkinter event or None
        :return     None
        :exception  None
        :Called by  Spinbox command, <Return>, and <FocusOut>
        """
        try:
            min_temp = float(self.color_min_var.get())  # Read the input text as a number
        except ValueError:                              # reject invalid input (empty, char)
            min_temp = self.color_min_value             # Rollback to previous value

        if not math.isfinite(min_temp):                 # invailed value (NaN, infinite)
            min_temp = self.color_min_value             # Rollback to previous value

        min_temp = round(min_temp, 1)                   # Round the lower limit to one decimal place.

        # 上限の確定値より0.1℃以上低く、-20℃以上に収める。
        max_allowed = round(self.color_max_value - 0.1, 1)
        min_temp = max(-20.0, min(max_allowed, min_temp))

        self.color_min_value = min_temp
        self.color_min_var.set(f"{min_temp:.1f}")
    #endregion

    #######################################################
    # LOG FUNCTIONS
    #######################################################
    #region log func
    def append_log(self, message):
        """function 'append_log'
        :Summary    Appends a log message to the GUI log area.
        :概要       GUI のログ表示エリアにログメッセージを追加する。
        :arg1       self
        :arg2       message  'str'  log message to display
        :return     None
        :exception  None
        :Called by  main.py and GUI methods in this class
        """
        max_log_lines = self.MAX_LOG_LINES

        self.scrolled_log.config(state=tk.NORMAL) # edit log mode
        self.scrolled_log.insert(tk.END, message + "\n")

        line_count = int(self.scrolled_log.index("end-1c").split(".")[0])   # count lines
        while line_count > max_log_lines:
            self.scrolled_log.delete("1.0", "2.0")  # delete first line
            line_count = int(self.scrolled_log.index("end-1c").split(".")[0])

        self.scrolled_log.see(tk.END)   # autoscroll to end
        self.scrolled_log.config(state=tk.DISABLED) # not edit log
    #endregion

