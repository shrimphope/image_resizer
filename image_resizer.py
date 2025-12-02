import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import threading
import logging

# 配置日志记录
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("image_resizer.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ImageResizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片分辨率修改工具")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 设置中文字体
        self.font_config()
        
        # 图片列表和当前选择的图片索引
        self.image_files = []
        self.current_image_index = -1
        self.preview_image = None
        self.original_image = None
        
        # 创建界面
        self.create_widgets()
        
        # 设置样式
        self.style = ttk.Style()
        self.style.configure("TButton", font=self.normal_font)
        self.style.configure("TLabel", font=self.normal_font)
        self.style.configure("TEntry", font=self.normal_font)
        self.style.configure("TCheckbutton", font=self.normal_font)
        
    def font_config(self):
        """配置字体以确保中文正常显示"""
        self.normal_font = ("SimHei", 10)
        self.title_font = ("SimHei", 12, "bold")
        self.small_font = ("SimHei", 9)
    
    def create_widgets(self):
        """创建所有界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部控制按钮区
        control_frame = ttk.Frame(main_frame, padding="5")
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(control_frame, text="选择图片", command=self.select_images).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="保存当前图片", command=self.save_current_image).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="批量保存", command=self.batch_save_images).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="清除列表", command=self.clear_image_list).pack(side=tk.LEFT, padx=5)
        
        # 左侧图片列表和右侧预览区分割
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧图片列表
        list_frame = ttk.Frame(content_frame, width=250)
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 10))
        
        ttk.Label(list_frame, text="已选择的图片", font=self.title_font).pack(anchor=tk.W, pady=(0, 5))
        
        # 图片列表框
        self.image_listbox = tk.Listbox(list_frame, font=self.normal_font, selectmode=tk.SINGLE)
        self.image_listbox.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        self.image_listbox.bind('<<ListboxSelect>>', self.on_image_select)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.image_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.image_listbox.config(yscrollcommand=scrollbar.set)
        
        # 右侧预览和设置区域
        right_frame = ttk.Frame(content_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 预览区域
        preview_frame = ttk.LabelFrame(right_frame, text="图片预览", padding="5")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 预览画布
        self.preview_canvas = tk.Canvas(preview_frame, bg="lightgray", highlightthickness=0)
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 图片信息区域
        info_frame = ttk.LabelFrame(right_frame, text="图片信息", padding="5")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 原始尺寸信息
        ttk.Label(info_frame, text="原始尺寸:", font=self.normal_font).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.original_size_var = tk.StringVar(value="- x -")
        ttk.Label(info_frame, textvariable=self.original_size_var, font=self.normal_font).grid(row=0, column=1, sticky=tk.W, pady=2)
        
        ttk.Label(info_frame, text="文件大小:", font=self.normal_font).grid(row=1, column=0, sticky=tk.W, pady=2)
        self.file_size_var = tk.StringVar(value="-")
        ttk.Label(info_frame, textvariable=self.file_size_var, font=self.normal_font).grid(row=1, column=1, sticky=tk.W, pady=2)
        
        # 新尺寸设置区域
        resize_frame = ttk.LabelFrame(right_frame, text="调整尺寸设置", padding="5")
        resize_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 宽度和高度输入
        ttk.Label(resize_frame, text="宽度:", font=self.normal_font).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.width_var = tk.StringVar()
        ttk.Entry(resize_frame, textvariable=self.width_var, width=10, font=self.normal_font).grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(resize_frame, text="高度:", font=self.normal_font).grid(row=0, column=2, sticky=tk.W, pady=2)
        self.height_var = tk.StringVar()
        ttk.Entry(resize_frame, textvariable=self.height_var, width=10, font=self.normal_font).grid(row=0, column=3, padx=5, pady=2)
        
        # 保持纵横比复选框
        self.keep_ratio_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(resize_frame, text="保持纵横比", variable=self.keep_ratio_var).grid(row=0, column=4, padx=5, pady=2)
        
        # 调整按钮
        ttk.Button(resize_frame, text="应用调整", command=self.resize_preview).grid(row=1, column=0, columnspan=5, pady=5)
        
        # 保存设置区域
        save_frame = ttk.LabelFrame(right_frame, text="保存设置", padding="5")
        save_frame.pack(fill=tk.X)
        
        # 文件格式选择
        ttk.Label(save_frame, text="输出格式:", font=self.normal_font).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.format_var = tk.StringVar(value="png")
        format_combo = ttk.Combobox(save_frame, textvariable=self.format_var, values=["png", "jpg", "jpeg", "bmp", "tif", "tiff"], width=8, font=self.normal_font)
        format_combo.grid(row=0, column=1, padx=5, pady=2)
        format_combo.state(['readonly'])
        
        # 质量设置（仅对有损格式有效）
        ttk.Label(save_frame, text="质量:", font=self.normal_font).grid(row=0, column=2, sticky=tk.W, pady=2)
        self.quality_var = tk.IntVar(value=95)
        quality_scale = ttk.Scale(save_frame, from_=1, to=100, orient=tk.HORIZONTAL, variable=self.quality_var, length=150)
        quality_scale.grid(row=0, column=3, padx=5, pady=2)
        self.quality_label = ttk.Label(save_frame, text="95", font=self.normal_font)
        self.quality_label.grid(row=0, column=4, padx=2, pady=2)
        quality_scale.bind("<Motion>", self.update_quality_label)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, font=self.small_font)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def update_quality_label(self, event):
        """更新质量标签显示"""
        self.quality_label.config(text=str(self.quality_var.get()))
    
    def select_images(self):
        """选择图片文件"""
        file_types = [
            ("所有支持的图片", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff"),
            ("JPEG图片", "*.jpg *.jpeg"),
            ("PNG图片", "*.png"),
            ("BMP图片", "*.bmp"),
            ("TIFF图片", "*.tif *.tiff"),
            ("所有文件", "*.*")
        ]
        
        files = filedialog.askopenfilenames(title="选择图片文件", filetypes=file_types)
        
        if files:
            # 添加新文件到列表，避免重复
            new_files = [f for f in files if f not in self.image_files]
            self.image_files.extend(new_files)
            
            # 更新列表框显示
            for file_path in new_files:
                filename = os.path.basename(file_path)
                self.image_listbox.insert(tk.END, filename)
            
            # 如果是第一次选择图片，自动选中第一张
            if self.current_image_index == -1 and self.image_files:
                self.image_listbox.selection_set(0)
                self.image_listbox.see(0)
                self.on_image_select(None)
            
            self.status_var.set(f"已选择 {len(self.image_files)} 张图片")
    
    def on_image_select(self, event):
        """当用户在列表中选择图片时调用"""
        selection = self.image_listbox.curselection()
        if not selection:
            return
        
        self.current_image_index = selection[0]
        file_path = self.image_files[self.current_image_index]
        
        try:
            # 加载并显示图片信息
            self.original_image = Image.open(file_path)
            width, height = self.original_image.size
            
            # 更新图片信息
            self.original_size_var.set(f"{width} x {height}")
            
            # 获取文件大小
            file_size = os.path.getsize(file_path)
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024 * 1024:
                size_str = f"{file_size / 1024:.1f} KB"
            else:
                size_str = f"{file_size / (1024 * 1024):.1f} MB"
            self.file_size_var.set(size_str)
            
            # 设置默认调整尺寸为原始尺寸
            self.width_var.set(str(width))
            self.height_var.set(str(height))
            
            # 显示预览
            self.display_preview(self.original_image)
            
            self.status_var.set(f"已加载: {os.path.basename(file_path)}")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载图片失败: {str(e)}")
            self.status_var.set("加载图片失败")
    
    def display_preview(self, image):
        """在预览画布上显示图片"""
        # 清除画布
        self.preview_canvas.delete("all")
        
        # 获取画布尺寸
        canvas_width = self.preview_canvas.winfo_width() or 400
        canvas_height = self.preview_canvas.winfo_height() or 300
        
        # 计算缩放比例，保持纵横比
        img_width, img_height = image.size
        scale = min(canvas_width / img_width, canvas_height / img_height, 1.0)
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        # 缩放图片
        resized_img = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(resized_img)
        
        # 在画布中心显示图片
        x_pos = (canvas_width - new_width) // 2
        y_pos = (canvas_height - new_height) // 2
        self.preview_canvas.create_image(x_pos, y_pos, anchor=tk.NW, image=self.preview_image)
    
    def resize_preview(self):
        """调整预览图片尺寸"""
        if not self.original_image:
            return
        
        try:
            # 获取用户输入的宽度和高度
            new_width = int(self.width_var.get())
            new_height = int(self.height_var.get())
            
            # 验证输入
            if new_width <= 0 or new_height <= 0:
                raise ValueError("宽度和高度必须大于0")
            
            # 检查是否保持纵横比
            if self.keep_ratio_var.get():
                # 计算原始图片的宽高比
                orig_width, orig_height = self.original_image.size
                orig_ratio = orig_width / orig_height
                
                # 根据用户输入的宽度或高度，计算另一个维度
                # 假设用户先输入了一个值，或者刚刚修改了其中一个
                # 这里我们需要一种策略来决定以哪个为准
                # 简单的方法是：如果用户输入的宽高比与原始不同，则假设用户只修改了其中一个
                # 我们可以比较哪个输入更接近原始比例
                input_ratio = new_width / new_height
                
                # 如果输入比例与原始比例相差超过5%，则认为用户只修改了其中一个
                if abs(input_ratio - orig_ratio) > 0.05:
                    # 假设用户只修改了宽度，重新计算高度
                    if abs(new_width - orig_width) > abs(new_height - orig_height):
                        new_height = int(new_width / orig_ratio)
                        self.height_var.set(str(new_height))
                    # 假设用户只修改了高度，重新计算宽度
                    else:
                        new_width = int(new_height * orig_ratio)
                        self.width_var.set(str(new_width))
            
            # 调整图片尺寸
            resized_image = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 显示预览
            self.display_preview(resized_image)
            
            self.status_var.set(f"已调整预览尺寸为: {new_width} x {new_height}")
            
        except ValueError as e:
            messagebox.showerror("输入错误", f"请输入有效的数字: {str(e)}")
        except Exception as e:
            messagebox.showerror("错误", f"调整尺寸失败: {str(e)}")
    
    def save_current_image(self):
        """保存当前调整后的图片"""
        logger.debug("开始保存当前图片")
        if not self.original_image or self.current_image_index == -1:
            messagebox.showinfo("提示", "请先选择并调整一张图片")
            logger.warning("保存图片失败：未选择图片或当前图片索引无效")
            return
        
        try:
            # 获取保存参数
            new_width = int(self.width_var.get())
            new_height = int(self.height_var.get())
            output_format = self.format_var.get().upper()
            quality = self.quality_var.get()
            
            logger.debug(f"保存参数：宽度={new_width}, 高度={new_height}, 格式={output_format}, 质量={quality}")
            
            # 检查尺寸是否过大，避免内存溢出
            max_size = 32767  # Pillow的安全尺寸限制
            if new_width > max_size or new_height > max_size:
                messagebox.showerror("错误", f"图片尺寸过大（最大支持 {max_size}x{max_size}）")
                logger.warning(f"保存图片失败：尺寸过大 - {new_width}x{new_height}")
                return
            
            # 确保输出格式名称正确
            format_mapping = {
                'TIF': 'TIFF'  # PIL使用TIFF而不是TIF
            }
            if output_format in format_mapping:
                logger.debug(f"将格式 {output_format} 映射为 {format_mapping[output_format]}")
                output_format = format_mapping[output_format]
            
            # 记录原始图片信息
            logger.debug(f"原始图片尺寸：{self.original_image.width}x{self.original_image.height}, 模式：{self.original_image.mode}")
            
            # 调整图片，使用更适合放大的重采样方法
            resample_method = Image.Resampling.LANCZOS
            logger.debug(f"开始调整图片尺寸，使用重采样方法：{resample_method}")
            resized_image = self.original_image.resize((new_width, new_height), resample_method)
            logger.debug(f"图片调整完成，新尺寸：{resized_image.width}x{resized_image.height}, 模式：{resized_image.mode}")
            
            # 获取原始文件名
            original_file = self.image_files[self.current_image_index]
            original_dir, original_filename = os.path.split(original_file)
            base_name, _ = os.path.splitext(original_filename)
            
            # 弹出保存对话框
            default_filename = f"{base_name}_resized.{output_format.lower()}"
            logger.debug(f"默认保存文件名：{default_filename}")
            save_path = filedialog.asksaveasfilename(
                defaultextension=f".{output_format.lower()}",
                filetypes=[
                    (f"{output_format}文件", f"*.{output_format.lower()}"),
                    ("所有文件", "*.*")
                ],
                initialdir=original_dir,
                initialfile=default_filename
            )
            
            if save_path:
                logger.debug(f"用户选择的保存路径：{save_path}")
                try:
                    # 保存图片，根据格式和尺寸优化保存参数
                    save_params = {}
                    
                    if output_format in ['JPG', 'JPEG']:
                        # 对于放大的图片，适当调整质量参数
                        if new_width > self.original_image.width or new_height > self.original_image.height:
                            # 放大时使用稍低的质量以减少文件大小和保存时间
                            adjusted_quality = min(quality, 90)
                            save_params = {'format': output_format, 'quality': adjusted_quality, 'optimize': True}
                        else:
                            save_params = {'format': output_format, 'quality': quality, 'optimize': True}
                    elif output_format == 'PNG':
                        # PNG格式，根据尺寸调整压缩级别
                        if new_width > self.original_image.width or new_height > self.original_image.height:
                            # 放大时使用较低的压缩级别以加快保存速度
                            compress_level = 6
                        else:
                            compress_level = 9 - quality // 11
                        save_params = {'format': output_format, 'compress_level': compress_level}
                    elif output_format == 'TIF':
                        # 处理TIF格式，转换为PIL支持的TIFF格式
                        save_params = {'format': 'TIFF'}
                    else:
                        save_params = {'format': output_format}
                    
                    logger.debug(f"保存参数配置：{save_params}")
                    
                    # 保存图片
                    logger.debug("开始保存图片...")
                    resized_image.save(save_path, **save_params)
                    logger.info(f"图片保存成功：{save_path}")
                    
                    self.status_var.set(f"图片已保存至: {save_path}")
                    messagebox.showinfo("成功", "图片保存成功")
                    
                except MemoryError:
                    logger.error("保存图片失败：内存不足")
                    messagebox.showerror("错误", "内存不足，无法保存高分辨率图片。请尝试减小图片尺寸或使用其他格式。")
                    self.status_var.set("保存图片失败：内存不足")
                except Exception as save_error:
                    logger.exception(f"保存图片时发生错误：{save_error}")
                    messagebox.showerror("保存错误", f"保存图片时发生错误: {str(save_error)}")
                    self.status_var.set("保存图片失败")
                finally:
                    # 释放内存
                    logger.debug("释放调整后图片的内存")
                    del resized_image
        except ValueError as e:
            logger.error(f"输入错误：{e}")
            messagebox.showerror("输入错误", f"请输入有效的数字: {str(e)}")
        except Exception as e:
            logger.exception(f"处理图片时发生错误：{e}")
            messagebox.showerror("错误", f"处理图片失败: {str(e)}")
            self.status_var.set("处理图片失败")
    
    def batch_save_images(self):
        """批量保存调整后的图片"""
        logger.debug("开始批量保存图片")
        if not self.image_files:
            messagebox.showinfo("提示", "请先选择图片")
            logger.warning("批量保存失败：图片列表为空")
            return
        
        try:
            # 获取保存参数
            new_width = int(self.width_var.get())
            new_height = int(self.height_var.get())
            output_format = self.format_var.get().upper()
            quality = self.quality_var.get()
            
            logger.debug(f"批量保存参数：宽度={new_width}, 高度={new_height}, 格式={output_format}, 质量={quality}")
            
            # 检查尺寸是否过大，避免内存溢出
            max_size = 32767  # Pillow的安全尺寸限制
            if new_width > max_size or new_height > max_size:
                messagebox.showerror("错误", f"图片尺寸过大（最大支持 {max_size}x{max_size}）")
                logger.warning(f"批量保存失败：尺寸过大 - {new_width}x{new_height}")
                return
            
            # 确保输出格式名称正确
            format_mapping = {
                'TIF': 'TIFF'  # PIL使用TIFF而不是TIF
            }
            if output_format in format_mapping:
                logger.debug(f"将格式 {output_format} 映射为 {format_mapping[output_format]}")
                output_format = format_mapping[output_format]
            
            # 选择保存目录
            save_dir = filedialog.askdirectory(title="选择保存目录")
            if not save_dir:
                logger.info("用户取消了批量保存操作")
                return
            
            logger.debug(f"输出目录：{save_dir}")
            
            # 显示进度对话框
            progress_window = tk.Toplevel(self.root)
            progress_window.title("批量处理")
            progress_window.geometry("300x100")
            progress_window.transient(self.root)
            progress_window.grab_set()
            
            ttk.Label(progress_window, text="正在处理图片...", font=self.normal_font).pack(pady=10)
            progress_var = tk.DoubleVar()
            progress_bar = ttk.Progressbar(progress_window, variable=progress_var, maximum=len(self.image_files))
            progress_bar.pack(fill=tk.X, padx=20, pady=5)
            
            # 使用线程进行批量处理，避免界面卡死
            def process_images():
                success_count = 0
                error_count = 0
                error_files = []
                
                try:
                    logger.info(f"开始批量处理 {len(self.image_files)} 张图片")
                    
                    for i, file_path in enumerate(self.image_files):
                        # 更新进度
                        progress_var.set(i + 1)
                        progress_window.update_idletasks()
                        
                        try:
                            logger.debug(f"处理图片 {i + 1}/{len(self.image_files)}: {file_path}")
                            
                            # 处理单张图片
                            with Image.open(file_path) as img:
                                logger.debug(f"原始图片信息 - 尺寸: {img.width}x{img.height}, 模式: {img.mode}")
                                
                                # 调整图片，使用更适合放大的重采样方法
                                resample_method = Image.Resampling.LANCZOS
                                logger.debug(f"使用重采样方法 {resample_method} 调整图片尺寸")
                                resized_img = img.resize((new_width, new_height), resample_method)
                                logger.debug(f"图片调整完成，新尺寸: {resized_img.width}x{resized_img.height}, 模式: {resized_img.mode}")
                                
                                # 生成保存路径
                                filename = os.path.basename(file_path)
                                base_name, _ = os.path.splitext(filename)
                                save_path = os.path.join(save_dir, f"{base_name}_resized.{output_format.lower()}")
                                
                                logger.debug(f"准备保存到: {save_path}")
                                
                                try:
                                    # 根据格式和尺寸优化保存参数
                                    save_params = {}
                                    
                                    if output_format in ['JPG', 'JPEG']:
                                        # 对于放大的图片，适当调整质量参数
                                        if new_width > img.width or new_height > img.height:
                                            # 放大时使用稍低的质量以减少文件大小和保存时间
                                            adjusted_quality = min(quality, 90)
                                            save_params = {'format': output_format, 'quality': adjusted_quality, 'optimize': True}
                                        else:
                                            save_params = {'format': output_format, 'quality': quality, 'optimize': True}
                                    elif output_format == 'PNG':
                                        # PNG格式，根据尺寸调整压缩级别
                                        if new_width > img.width or new_height > img.height:
                                            # 放大时使用较低的压缩级别以加快保存速度
                                            compress_level = 6
                                        else:
                                            compress_level = 9 - quality // 11
                                        save_params = {'format': output_format, 'compress_level': compress_level}
                                    elif output_format == 'TIFF':
                                        # 处理TIFF格式
                                        save_params = {'format': 'TIFF'}
                                    else:
                                        save_params = {'format': output_format}
                                    
                                    logger.debug(f"保存参数: {save_params}")
                                    
                                    # 保存图片
                                    resized_img.save(save_path, **save_params)
                                    logger.info(f"成功保存: {save_path}")
                                    success_count += 1
                                    
                                except MemoryError:
                                    error_count += 1
                                    error_files.append(filename)
                                    logger.error(f"处理 {file_path} 时内存不足")
                                    # 继续处理其他图片
                                    continue
                                except Exception as save_error:
                                    error_count += 1
                                    error_files.append(filename)
                                    logger.exception(f"保存 {file_path} 时发生错误")
                                    # 继续处理其他图片
                                    continue
                                finally:
                                    # 释放内存
                                    logger.debug("释放调整后图片的内存")
                                    del resized_img
                        except Exception as img_error:
                            error_count += 1
                            error_files.append(os.path.basename(file_path))
                            logger.exception(f"处理 {file_path} 时发生错误")
                            # 继续处理其他图片
                            continue
                    
                    # 处理完成后显示结果摘要
                    result_message = f"批量处理完成！\n\n成功保存: {success_count} 张图片\n"
                    if error_count > 0:
                        result_message += f"保存失败: {error_count} 张图片\n\n失败的文件: {', '.join(error_files[:5])}"
                        if len(error_files) > 5:
                            result_message += f" 等{len(error_files)}个文件"
                    
                    logger.info(f"批量处理完成 - 成功: {success_count} 张, 失败: {error_count} 张")
                    self.root.after(0, lambda: messagebox.showinfo("批量处理结果", result_message))
                    self.status_var.set(f"批量处理完成，成功保存 {success_count} 张图片，失败 {error_count} 张")
                    
                except Exception as e:
                    logger.exception(f"批量处理过程中发生错误")
                    self.root.after(0, lambda: messagebox.showerror("错误", f"批量处理过程中发生错误: {str(e)}"))
                    self.status_var.set("批量处理失败")
                finally:
                    # 关闭进度窗口
                    self.root.after(0, progress_window.destroy)
            
            # 启动处理线程
            processing_thread = threading.Thread(target=process_images)
            processing_thread.daemon = True
            processing_thread.start()
            
        except ValueError as e:
            logger.error(f"批量处理输入错误: {e}")
            messagebox.showerror("输入错误", f"请输入有效的数字: {str(e)}")
        except Exception as e:
            logger.exception(f"批量处理失败: {e}")
            messagebox.showerror("错误", f"批量处理失败: {str(e)}")
            self.status_var.set("批量处理失败")
    
    def clear_image_list(self):
        """清除图片列表"""
        if self.image_files:
            if messagebox.askyesno("确认", "确定要清除所有图片吗？"):
                self.image_files = []
                self.current_image_index = -1
                self.original_image = None
                self.preview_image = None
                self.image_listbox.delete(0, tk.END)
                self.original_size_var.set("- x -")
                self.file_size_var.set("-")
                self.width_var.set("")
                self.height_var.set("")
                self.preview_canvas.delete("all")
                self.status_var.set("就绪")

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageResizerApp(root)
    
    # 处理窗口调整事件，更新预览
    def on_resize(event):
        if app.preview_image and app.original_image:
            try:
                # 获取当前是否已经调整过尺寸
                try:
                    new_width = int(app.width_var.get())
                    new_height = int(app.height_var.get())
                    # 如果输入有效，则显示调整后的预览
                    resized_image = app.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    app.display_preview(resized_image)
                except (ValueError, TypeError):
                    # 如果输入无效，则显示原始预览
                    app.display_preview(app.original_image)
            except Exception:
                pass
    
    root.bind("<Configure>", on_resize)
    
    # 启动应用
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import threading

class ImageResizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片分辨率修改工具")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 设置中文字体
        self.font_config()
        
        # 图片列表和当前选择的图片索引
        self.image_files = []
        self.current_image_index = -1
        self.preview_image = None
        self.original_image = None
        
        # 创建界面
        self.create_widgets()
        
        # 设置样式
        self.style = ttk.Style()
        self.style.configure("TButton", font=self.normal_font)
        self.style.configure("TLabel", font=self.normal_font)
        self.style.configure("TEntry", font=self.normal_font)
        self.style.configure("TCheckbutton", font=self.normal_font)
        
    def font_config(self):
        """配置字体以确保中文正常显示"""
        self.normal_font = ("SimHei", 10)
        self.title_font = ("SimHei", 12, "bold")
        self.small_font = ("SimHei", 9)
    
    def create_widgets(self):
        """创建所有界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部控制按钮区
        control_frame = ttk.Frame(main_frame, padding="5")
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(control_frame, text="选择图片", command=self.select_images).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="保存当前图片", command=self.save_current_image).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="批量保存", command=self.batch_save_images).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="清除列表", command=self.clear_image_list).pack(side=tk.LEFT, padx=5)
        
        # 左侧图片列表和右侧预览区分割
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧图片列表
        list_frame = ttk.Frame(content_frame, width=250)
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 10))
        
        ttk.Label(list_frame, text="已选择的图片", font=self.title_font).pack(anchor=tk.W, pady=(0, 5))
        
        # 图片列表框
        self.image_listbox = tk.Listbox(list_frame, font=self.normal_font, selectmode=tk.SINGLE)
        self.image_listbox.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        self.image_listbox.bind('<<ListboxSelect>>', self.on_image_select)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.image_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.image_listbox.config(yscrollcommand=scrollbar.set)
        
        # 右侧预览和设置区域
        right_frame = ttk.Frame(content_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 预览区域
        preview_frame = ttk.LabelFrame(right_frame, text="图片预览", padding="5")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 预览画布
        self.preview_canvas = tk.Canvas(preview_frame, bg="lightgray", highlightthickness=0)
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 图片信息区域
        info_frame = ttk.LabelFrame(right_frame, text="图片信息", padding="5")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 原始尺寸信息
        ttk.Label(info_frame, text="原始尺寸:", font=self.normal_font).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.original_size_var = tk.StringVar(value="- x -")
        ttk.Label(info_frame, textvariable=self.original_size_var, font=self.normal_font).grid(row=0, column=1, sticky=tk.W, pady=2)
        
        ttk.Label(info_frame, text="文件大小:", font=self.normal_font).grid(row=1, column=0, sticky=tk.W, pady=2)
        self.file_size_var = tk.StringVar(value="-")
        ttk.Label(info_frame, textvariable=self.file_size_var, font=self.normal_font).grid(row=1, column=1, sticky=tk.W, pady=2)
        
        # 新尺寸设置区域
        resize_frame = ttk.LabelFrame(right_frame, text="调整尺寸设置", padding="5")
        resize_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 宽度和高度输入
        ttk.Label(resize_frame, text="宽度:", font=self.normal_font).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.width_var = tk.StringVar()
        ttk.Entry(resize_frame, textvariable=self.width_var, width=10, font=self.normal_font).grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(resize_frame, text="高度:", font=self.normal_font).grid(row=0, column=2, sticky=tk.W, pady=2)
        self.height_var = tk.StringVar()
        ttk.Entry(resize_frame, textvariable=self.height_var, width=10, font=self.normal_font).grid(row=0, column=3, padx=5, pady=2)
        
        # 保持纵横比复选框
        self.keep_ratio_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(resize_frame, text="保持纵横比", variable=self.keep_ratio_var).grid(row=0, column=4, padx=5, pady=2)
        
        # 调整按钮
        ttk.Button(resize_frame, text="应用调整", command=self.resize_preview).grid(row=1, column=0, columnspan=5, pady=5)
        
        # 保存设置区域
        save_frame = ttk.LabelFrame(right_frame, text="保存设置", padding="5")
        save_frame.pack(fill=tk.X)
        
        # 文件格式选择
        ttk.Label(save_frame, text="输出格式:", font=self.normal_font).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.format_var = tk.StringVar(value="png")
        format_combo = ttk.Combobox(save_frame, textvariable=self.format_var, values=["png", "jpg", "jpeg", "bmp", "tif", "tiff"], width=8, font=self.normal_font)
        format_combo.grid(row=0, column=1, padx=5, pady=2)
        format_combo.state(['readonly'])
        
        # 质量设置（仅对有损格式有效）
        ttk.Label(save_frame, text="质量:", font=self.normal_font).grid(row=0, column=2, sticky=tk.W, pady=2)
        self.quality_var = tk.IntVar(value=95)
        quality_scale = ttk.Scale(save_frame, from_=1, to=100, orient=tk.HORIZONTAL, variable=self.quality_var, length=150)
        quality_scale.grid(row=0, column=3, padx=5, pady=2)
        self.quality_label = ttk.Label(save_frame, text="95", font=self.normal_font)
        self.quality_label.grid(row=0, column=4, padx=2, pady=2)
        quality_scale.bind("<Motion>", self.update_quality_label)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, font=self.small_font)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def update_quality_label(self, event):
        """更新质量标签显示"""
        self.quality_label.config(text=str(self.quality_var.get()))
    
    def select_images(self):
        """选择图片文件"""
        file_types = [
            ("所有支持的图片", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff"),
            ("JPEG图片", "*.jpg *.jpeg"),
            ("PNG图片", "*.png"),
            ("BMP图片", "*.bmp"),
            ("TIFF图片", "*.tif *.tiff"),
            ("所有文件", "*.*")
        ]
        
        files = filedialog.askopenfilenames(title="选择图片文件", filetypes=file_types)
        
        if files:
            # 添加新文件到列表，避免重复
            new_files = [f for f in files if f not in self.image_files]
            self.image_files.extend(new_files)
            
            # 更新列表框显示
            for file_path in new_files:
                filename = os.path.basename(file_path)
                self.image_listbox.insert(tk.END, filename)
            
            # 如果是第一次选择图片，自动选中第一张
            if self.current_image_index == -1 and self.image_files:
                self.image_listbox.selection_set(0)
                self.image_listbox.see(0)
                self.on_image_select(None)
            
            self.status_var.set(f"已选择 {len(self.image_files)} 张图片")
    
    def on_image_select(self, event):
        """当用户在列表中选择图片时调用"""
        selection = self.image_listbox.curselection()
        if not selection:
            return
        
        self.current_image_index = selection[0]
        file_path = self.image_files[self.current_image_index]
        
        try:
            # 加载并显示图片信息
            self.original_image = Image.open(file_path)
            width, height = self.original_image.size
            
            # 更新图片信息
            self.original_size_var.set(f"{width} x {height}")
            
            # 获取文件大小
            file_size = os.path.getsize(file_path)
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024 * 1024:
                size_str = f"{file_size / 1024:.1f} KB"
            else:
                size_str = f"{file_size / (1024 * 1024):.1f} MB"
            self.file_size_var.set(size_str)
            
            # 设置默认调整尺寸为原始尺寸
            self.width_var.set(str(width))
            self.height_var.set(str(height))
            
            # 显示预览
            self.display_preview(self.original_image)
            
            self.status_var.set(f"已加载: {os.path.basename(file_path)}")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载图片失败: {str(e)}")
            self.status_var.set("加载图片失败")
    
    def display_preview(self, image):
        """在预览画布上显示图片"""
        # 清除画布
        self.preview_canvas.delete("all")
        
        # 获取画布尺寸
        canvas_width = self.preview_canvas.winfo_width() or 400
        canvas_height = self.preview_canvas.winfo_height() or 300
        
        # 计算缩放比例，保持纵横比
        img_width, img_height = image.size
        scale = min(canvas_width / img_width, canvas_height / img_height, 1.0)
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        # 缩放图片
        resized_img = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(resized_img)
        
        # 在画布中心显示图片
        x_pos = (canvas_width - new_width) // 2
        y_pos = (canvas_height - new_height) // 2
        self.preview_canvas.create_image(x_pos, y_pos, anchor=tk.NW, image=self.preview_image)
    
    def resize_preview(self):
        """调整预览图片尺寸"""
        if not self.original_image:
            return
        
        try:
            # 获取用户输入的宽度和高度
            new_width = int(self.width_var.get())
            new_height = int(self.height_var.get())
            
            # 验证输入
            if new_width <= 0 or new_height <= 0:
                raise ValueError("宽度和高度必须大于0")
            
            # 检查是否保持纵横比
            if self.keep_ratio_var.get():
                # 计算原始图片的宽高比
                orig_width, orig_height = self.original_image.size
                orig_ratio = orig_width / orig_height
                
                # 根据用户输入的宽度或高度，计算另一个维度
                # 假设用户先输入了一个值，或者刚刚修改了其中一个
                # 这里我们需要一种策略来决定以哪个为准
                # 简单的方法是：如果用户输入的宽高比与原始不同，则假设用户只修改了其中一个
                # 我们可以比较哪个输入更接近原始比例
                input_ratio = new_width / new_height
                
                # 如果输入比例与原始比例相差超过5%，则认为用户只修改了其中一个
                if abs(input_ratio - orig_ratio) > 0.05:
                    # 假设用户只修改了宽度，重新计算高度
                    if abs(new_width - orig_width) > abs(new_height - orig_height):
                        new_height = int(new_width / orig_ratio)
                        self.height_var.set(str(new_height))
                    # 假设用户只修改了高度，重新计算宽度
                    else:
                        new_width = int(new_height * orig_ratio)
                        self.width_var.set(str(new_width))
            
            # 调整图片尺寸
            resized_image = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 显示预览
            self.display_preview(resized_image)
            
            self.status_var.set(f"已调整预览尺寸为: {new_width} x {new_height}")
            
        except ValueError as e:
            messagebox.showerror("输入错误", f"请输入有效的数字: {str(e)}")
        except Exception as e:
            messagebox.showerror("错误", f"调整尺寸失败: {str(e)}")
    
    def save_current_image(self):
        """保存当前调整后的图片"""
        if not self.original_image or self.current_image_index == -1:
            messagebox.showinfo("提示", "请先选择并调整一张图片")
            return
        
        try:
            # 获取保存参数
            new_width = int(self.width_var.get())
            new_height = int(self.height_var.get())
            output_format = self.format_var.get().upper()
            quality = self.quality_var.get()
            
            # 调整图片
            resized_image = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 获取原始文件名
            original_file = self.image_files[self.current_image_index]
            original_dir, original_filename = os.path.split(original_file)
            base_name, _ = os.path.splitext(original_filename)
            
            # 弹出保存对话框
            default_filename = f"{base_name}_resized.{output_format.lower()}"
            save_path = filedialog.asksaveasfilename(
                defaultextension=f".{output_format.lower()}",
                filetypes=[
                    (f"{output_format}文件", f"*.{output_format.lower()}"),
                    ("所有文件", "*.*")
                ],
                initialdir=original_dir,
                initialfile=default_filename
            )
            
            if save_path:
                # 保存图片，根据格式设置参数
                if output_format in ['JPG', 'JPEG']:
                    resized_image.save(save_path, format=output_format, quality=quality, optimize=True)
                elif output_format == 'PNG':
                    # PNG是无损格式，quality参数的含义不同
                    resized_image.save(save_path, format=output_format, compress_level=9 - quality // 11)
                else:
                    resized_image.save(save_path, format=output_format)
                
                self.status_var.set(f"图片已保存至: {save_path}")
                messagebox.showinfo("成功", "图片保存成功")
                
        except Exception as e:
            messagebox.showerror("错误", f"保存图片失败: {str(e)}")
            self.status_var.set("保存图片失败")
    
    def batch_save_images(self):
        """批量保存调整后的图片"""
        if not self.image_files:
            messagebox.showinfo("提示", "请先选择图片")
            return
        
        try:
            # 获取保存参数
            new_width = int(self.width_var.get())
            new_height = int(self.height_var.get())
            output_format = self.format_var.get().upper()
            quality = self.quality_var.get()
            
            # 选择保存目录
            save_dir = filedialog.askdirectory(title="选择保存目录")
            if not save_dir:
                return
            
            # 显示进度对话框
            progress_window = tk.Toplevel(self.root)
            progress_window.title("批量处理")
            progress_window.geometry("300x100")
            progress_window.transient(self.root)
            progress_window.grab_set()
            
            ttk.Label(progress_window, text="正在处理图片...", font=self.normal_font).pack(pady=10)
            progress_var = tk.DoubleVar()
            progress_bar = ttk.Progressbar(progress_window, variable=progress_var, maximum=len(self.image_files))
            progress_bar.pack(fill=tk.X, padx=20, pady=5)
            
            # 使用线程进行批量处理，避免界面卡死
            def process_images():
                try:
                    for i, file_path in enumerate(self.image_files):
                        # 更新进度
                        progress_var.set(i + 1)
                        progress_window.update_idletasks()
                        
                        # 处理图片
                        with Image.open(file_path) as img:
                            resized_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                            
                            # 生成保存路径
                            filename = os.path.basename(file_path)
                            base_name, _ = os.path.splitext(filename)
                            save_path = os.path.join(save_dir, f"{base_name}_resized.{output_format.lower()}")
                            
                            # 保存图片
                            if output_format in ['JPG', 'JPEG']:
                                resized_img.save(save_path, format=output_format, quality=quality, optimize=True)
                            elif output_format == 'PNG':
                                resized_img.save(save_path, format=output_format, compress_level=9 - quality // 11)
                            else:
                                resized_img.save(save_path, format=output_format)
                    
                    # 处理完成后显示消息
                    self.root.after(0, lambda: messagebox.showinfo("成功", f"所有 {len(self.image_files)} 张图片已保存"))
                    self.status_var.set(f"批量处理完成，已保存 {len(self.image_files)} 张图片")
                    
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror("错误", f"批量处理失败: {str(e)}"))
                    self.status_var.set("批量处理失败")
                finally:
                    # 关闭进度窗口
                    self.root.after(0, progress_window.destroy)
            
            # 启动处理线程
            processing_thread = threading.Thread(target=process_images)
            processing_thread.daemon = True
            processing_thread.start()
            
        except ValueError as e:
            messagebox.showerror("输入错误", f"请输入有效的数字: {str(e)}")
    
    def clear_image_list(self):
        """清除图片列表"""
        if self.image_files:
            if messagebox.askyesno("确认", "确定要清除所有图片吗？"):
                self.image_files = []
                self.current_image_index = -1
                self.original_image = None
                self.preview_image = None
                self.image_listbox.delete(0, tk.END)
                self.original_size_var.set("- x -")
                self.file_size_var.set("-")
                self.width_var.set("")
                self.height_var.set("")
                self.preview_canvas.delete("all")
                self.status_var.set("就绪")

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageResizerApp(root)
    
    # 处理窗口调整事件，更新预览
    def on_resize(event):
        if app.preview_image and app.original_image:
            try:
                # 获取当前是否已经调整过尺寸
                try:
                    new_width = int(app.width_var.get())
                    new_height = int(app.height_var.get())
                    # 如果输入有效，则显示调整后的预览
                    resized_image = app.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    app.display_preview(resized_image)
                except (ValueError, TypeError):
                    # 如果输入无效，则显示原始预览
                    app.display_preview(app.original_image)
            except Exception:
                pass
    
    root.bind("<Configure>", on_resize)
    
    # 启动应用
    root.mainloop()