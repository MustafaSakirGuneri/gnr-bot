import os
import glob
import time
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


# Hedef platform yapılandırması (kendi sitenize göre güncelleyin)
BASE_URL = "https://example-ecommerce.com"
ADMIN_URL = f"{BASE_URL}/admin"
PRODUCTS_URL = f"{ADMIN_URL}/urunler"
NEW_PRODUCT_URL = f"{PRODUCTS_URL}/yeni"


class GNRBotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GNR-BOT v1.0 - E-Ticaret Otomasyon Sistemi")
        self.root.geometry("800x820")
        self.root.configure(bg="#1e1e1e")

        self.folder_path = ""
        self.excel_path = ""
        self.txt_path = ""
        self.is_running = False

        self.profile_dir = os.path.join(os.getcwd(), "selenium_chrome_profile")
        self.init_ui()

    def init_ui(self):
        tk.Label(
            self.root,
            text="GNR-BOT | Çoklu Ürün ve İlan Otomasyonu",
            font=("Arial", 18, "bold"),
            bg="#1e1e1e",
            fg="#ffffff",
        ).pack(pady=(15, 5))

        tk.Label(
            self.root,
            text="Excel + TXT + Görsel Otomasyon Paneli",
            font=("Arial", 10),
            bg="#1e1e1e",
            fg="#888888",
        ).pack(pady=(0, 10))

        # Klasör seçim alanı
        f_frame = tk.Frame(self.root, bg="#2d2d2d", padx=10, pady=10)
        f_frame.pack(fill="x", padx=20, pady=5)

        tk.Button(
            f_frame,
            text="Klasör Seç (Excel, TXT, Görseller)",
            command=self.select_directory,
            bg="#007acc",
            fg="white",
            font=("Arial", 10, "bold"),
            relief="flat",
        ).pack(side="left", padx=10)

        self.lbl_path = tk.Label(
            f_frame,
            text="Seçilen klasör yok...",
            bg="#2d2d2d",
            fg="#cccccc",
            font=("Arial", 10),
        )
        self.lbl_path.pack(side="left", padx=10)

        # Sabit parametreler paneli
        cfg_frame = tk.LabelFrame(
            self.root,
            text=" Sabit Parametreler ",
            bg="#2d2d2d",
            fg="#ffcc00",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=10,
        )
        cfg_frame.pack(fill="x", padx=20, pady=5)

        tk.Label(cfg_frame, text="Marka:", bg="#2d2d2d", fg="#ffffff", font=("Arial", 9)).grid(
            row=0, column=0, sticky="w", padx=5, pady=2
        )
        self.txt_brand = tk.Entry(cfg_frame, width=20, font=("Arial", 9))
        self.txt_brand.insert(0, "ORNEK_MARKA")
        self.txt_brand.grid(row=0, column=1, sticky="w", padx=5, pady=2)

        tk.Label(cfg_frame, text="Filtreler:", bg="#2d2d2d", fg="#ffffff", font=("Arial", 9)).grid(
            row=0, column=2, sticky="w", padx=5, pady=2
        )
        self.txt_filters = tk.Entry(cfg_frame, width=30, font=("Arial", 9))
        self.txt_filters.insert(0, "Filtre 1, Filtre 2, Filtre 3")
        self.txt_filters.grid(row=0, column=3, sticky="w", padx=5, pady=2)

        tk.Label(cfg_frame, text="Kısa Açıklama:", bg="#2d2d2d", fg="#ffffff", font=("Arial", 9)).grid(
            row=1, column=0, sticky="w", padx=5, pady=5
        )
        self.txt_short = tk.Entry(cfg_frame, width=65, font=("Arial", 9))
        self.txt_short.insert(0, "Ürün için varsayılan kısa açıklama metnini buraya girin.")
        self.txt_short.grid(row=1, column=1, columnspan=3, sticky="w", padx=5, pady=5)

        # Giriş kontrolü
        auth_frame = tk.Frame(self.root, bg="#1e1e1e")
        auth_frame.pack(fill="x", padx=20, pady=5)

        self.login_check = tk.BooleanVar(value=True)
        tk.Checkbutton(
            auth_frame,
            text=" Giriş Adımı Beklet (25 sn)",
            variable=self.login_check,
            bg="#1e1e1e",
            fg="#ffcc00",
            selectcolor="#2d2d2d",
            font=("Arial", 9, "bold"),
        ).pack(anchor="w")

        # Kontrol butonları
        b_frame = tk.Frame(self.root, bg="#1e1e1e")
        b_frame.pack(fill="x", padx=20, pady=10)

        tk.Button(
            b_frame,
            text="OTOMASYONU BAŞLAT",
            command=self.start_thread,
            bg="#28a745",
            fg="white",
            font=("Arial", 11, "bold"),
            height=2,
            relief="flat",
        ).pack(side="left", fill="x", expand=True, padx=5)

        tk.Button(
            b_frame,
            text="Durdur",
            command=self.stop_bot,
            bg="#dc3545",
            fg="white",
            font=("Arial", 11, "bold"),
            height=2,
            relief="flat",
        ).pack(side="right", fill="x", expand=True, padx=5)

        # Log konsolu
        tk.Label(
            self.root,
            text="İşlem Logları:",
            bg="#1e1e1e",
            fg="#ffffff",
            font=("Arial", 10, "bold"),
        ).pack(anchor="w", padx=20, pady=(5, 2))

        self.console = tk.Text(
            self.root,
            bg="#121212",
            fg="#00ff00",
            font=("Consolas", 10),
            insertbackground="white",
        )
        self.console.pack(padx=20, pady=5, fill="both", expand=True)

        self.log_msg("GNR-BOT hazır. Çalışma klasörünü seçin.")

    def log_msg(self, text):
        stamp = time.strftime("[%H:%M:%S] ")
        self.console.insert("end", stamp + str(text) + "\n")
        self.console.see("end")

    def clean_val(self, val):
        if pd.isna(val):
            return ""
        s = str(val).strip()
        if s.endswith(".0"):
            s = s[:-2]
        return s

    def parse_price(self, val):
        if pd.isna(val):
            return "0"
        s = str(val).strip()
        if s.endswith(".0"):
            s = s[:-2]
        if "." in s and "," in s:
            s = s.replace(".", "").replace(",", ".")
        elif "." in s and "," not in s:
            s = s.replace(".", "")
        elif "," in s:
            s = s.replace(",", ".")
        return s

    def select_directory(self):
        d = filedialog.askdirectory(title="Ürün Klasörünü Seç")
        if d:
            self.folder_path = d
            self.lbl_path.config(text=os.path.basename(d), fg="#ffffff")
            self.log_msg(f"Klasör seçildi: {d}")

            excels = glob.glob(os.path.join(d, "*.xlsx")) + glob.glob(os.path.join(d, "*.csv"))
            if excels:
                self.excel_path = excels[0]
                self.log_msg(f"Excel/CSV dosyası bulundu: {os.path.basename(self.excel_path)}")
            else:
                self.log_msg("Uyarı: Klasörde Excel/CSV dosyası bulunamadı!")

            txts = glob.glob(os.path.join(d, "*.txt"))
            self.txt_path = ""
            for t in txts:
                name = os.path.basename(t).lower()
                if "kisa" not in name and "kısa" not in name:
                    self.txt_path = t
                    break

            if self.txt_path:
                self.log_msg(f"Uzun açıklama TXT dosyası bulundu: {os.path.basename(self.txt_path)}")

    def start_thread(self):
        if not self.folder_path or not self.excel_path:
            messagebox.showwarning("Eksik", "Lütfen önce geçerli bir klasör seçin.")
            return
        if not self.is_running:
            self.is_running = True
            threading.Thread(target=self.run_bot, daemon=True).start()

    def stop_bot(self):
        if self.is_running:
            self.is_running = False
            self.log_msg("Durdurma sinyali verildi...")

    def make_title(self, raw, pn, brand):
        t_str = self.clean_val(raw)
        p_str = self.clean_val(pn)
        suffix = "Endüstriyel Ürün"
        return " ".join([p for p in [brand, t_str, suffix, p_str] if p])

    def make_sku(self, brand, raw, pn):
        t_str = self.clean_val(raw)
        p_str = self.clean_val(pn)
        words = t_str.split()
        model = " ".join(words[:2]) if len(words) >= 2 else t_str
        base = f"{brand} {model}".replace(" ", "-").upper()
        return f"{base}-{p_str}" if p_str else base

    def get_cat(self, t_val):
        s = str(t_val).lower() if pd.notna(t_val) else ""
        if "tip_a" in s:
            return "cat_001"
        if "tip_b" in s:
            return "cat_002"
        return "cat_default"

    def get_curr(self, c_val):
        s = str(c_val).strip().upper() if pd.notna(c_val) else "EUR"
        if "USD" in s or "$" in s:
            return "USD"
        if "TL" in s or "TRY" in s or "₺" in s:
            return "TRY"
        return "EUR"

    def load_txt(self, title, sku, pn):
        long_d = ""
        if self.txt_path and os.path.exists(self.txt_path):
            try:
                with open(self.txt_path, "r", encoding="utf-8") as f:
                    content = f.read()
                content = content.replace("{URUN_ADI}", str(title))
                content = content.replace("{SKU}", str(sku))
                content = content.replace("{PN_NO}", self.clean_val(pn))

                if "UZUN_ACIKLAMA" in content:
                    parts = content.split(":", 1) if ":" in content else content.split("=", 1)
                    long_d = parts[1].strip() if len(parts) > 1 else content.strip()
                else:
                    long_d = content.strip()
            except Exception as e:
                self.log_msg(f"TXT okuma hatası: {e}")
        return long_d

    def get_images(self):
        imgs = []
        for ext in ["*.jpg", "*.jpeg", "*.png", "*.webp"]:
            imgs.extend(glob.glob(os.path.join(self.folder_path, ext)))
        return sorted(list(set(imgs)))

    def apply_filters(self, driver, wait, f_list):
        for f in f_list:
            try:
                el = wait.until(
                    EC.presence_of_element_located(
                        (By.XPATH, f"//button[contains(normalize-space(), '{f}')]")
                    )
                )
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
                time.sleep(0.3)
                driver.execute_script("arguments[0].click();", el)
                self.log_msg(f"  -> Filtre seçildi: {f}")
                time.sleep(0.4)
            except Exception as e:
                self.log_msg(f"  [Uyarı] Filtre seçilemedi ({f}): {e}")

        try:
            save_btn = wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, "//button[contains(normalize-space(), 'Filtreleri Kaydet')]")
                )
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", save_btn)
            driver.execute_script("arguments[0].click();", save_btn)
            self.log_msg("  -> Filtreler kaydedildi.")
            time.sleep(1)
        except Exception as e:
            self.log_msg(f"  [Uyarı] Filtreleri kaydetme hatası: {e}")

    def run_bot(self):
        self.log_msg("Otomasyon hazırlanıyor...")

        target_brand = self.txt_brand.get().strip()
        custom_short = self.txt_short.get().strip()
        filters = [f.strip() for f in self.txt_filters.get().split(",") if f.strip()]

        try:
            df = (
                pd.read_csv(self.excel_path)
                if self.excel_path.endswith(".csv")
                else pd.read_excel(self.excel_path)
            )
            total = len(df)
            self.log_msg(f"Toplam {total} satır veri işlenecek. Hedef Marka: {target_brand}")

            images = self.get_images()
            self.log_msg(f"Yüklenecek sabit görsel sayısı: {len(images)}")

            self.log_msg("Chrome başlatılıyor...")
            opts = webdriver.ChromeOptions()
            opts.add_argument("--start-maximized")
            opts.add_argument("--disable-gpu")
            opts.add_argument("--no-sandbox")
            opts.add_argument(f"--user-data-dir={self.profile_dir}")

            driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
            wait = WebDriverWait(driver, 15)

            # İlk giriş ve manuel oturum kontrolü
            self.log_msg(f"Ana siteye bağlanılıyor: {BASE_URL}")
            driver.get(BASE_URL)
            time.sleep(2)

            if self.login_check.get():
                self.log_msg("Manuel giriş için 25 saniye bekleniyor...")
                time.sleep(25)

            self.log_msg("Yönetim paneline geçiliyor...")
            driver.get(ADMIN_URL)
            time.sleep(3)

            for idx, row in df.iterrows():
                if not self.is_running:
                    self.log_msg("İşlem kullanıcı tarafından durduruldu.")
                    break

                row_idx = idx + 1
                self.log_msg(f"\n--- ÜRÜN İŞLENİYOR [{row_idx}/{total}] ---")

                driver.get(PRODUCTS_URL)
                time.sleep(2)

                try:
                    btn_new = wait.until(
                        EC.element_to_be_clickable(
                            (By.XPATH, "//a[contains(@href, '/admin/urunler/yeni')]")
                        )
                    )
                    btn_new.click()
                except Exception:
                    driver.get(NEW_PRODUCT_URL)

                time.sleep(2)

                r_dict = {}
                for k, v in row.items():
                    key_clean = str(k).strip().replace("I", "ı").replace("İ", "i").lower()
                    r_dict[key_clean] = v

                # Sütun eşleştirmeleri
                raw_t = next(
                    (
                        r_dict[k]
                        for k in ["ürün adı", "ürün adi", "urun adi", "urun_adi", "model", "ürün", "urun"]
                        if k in r_dict and pd.notna(r_dict[k])
                    ),
                    "",
                )
                pn = next(
                    (
                        r_dict[k]
                        for k in ["pn no", "pn_no", "pn", "parça kodu", "parca kodu", "üretici kodu"]
                        if k in r_dict and pd.notna(r_dict[k])
                    ),
                    "",
                )
                raw_f = next(
                    (
                        r_dict[k]
                        for k in ["liste fiyatı", "liste fiyati", "fiyat", "net fiyat", "tutar", "price"]
                        if k in r_dict and pd.notna(r_dict[k])
                    ),
                    0,
                )
                curr_raw = next(
                    (
                        r_dict[k]
                        for k in ["para birimi", "para_birimi", "pb", "currency"]
                        if k in r_dict and pd.notna(r_dict[k])
                    ),
                    "EUR",
                )
                type_val = next(
                    (
                        r_dict[k]
                        for k in ["tür", "tur", "tip", "kategori"]
                        if k in r_dict and pd.notna(r_dict[k])
                    ),
                    "tip_a",
                )

                price = self.parse_price(raw_f)
                currency = self.get_curr(curr_raw)
                title = self.make_title(raw_t, pn, target_brand)
                sku = self.make_sku(target_brand, raw_t, pn)
                long_desc = self.load_txt(title, sku, pn)
                cat_val = self.get_cat(type_val)

                self.log_msg(f"İsim: {title} | Fiyat: {price} {currency}")

                # Temel form alanları
                try:
                    name_input = wait.until(
                        EC.presence_of_element_located(
                            (
                                By.XPATH,
                                "//input[not(@placeholder) and not(@type='number') and not(@type='hidden') and not(@type='file') and not(@type='checkbox') and not(@type='radio')]",
                            )
                        )
                    )
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", name_input)
                    time.sleep(0.2)
                    name_input.clear()
                    name_input.send_keys(title)
                except Exception as e:
                    self.log_msg(f"[Uyarı] Ürün adı yazılamadı: {e}")

                try:
                    driver.find_element(By.XPATH, "//input[@placeholder='EBR-XXX-001']").send_keys(sku)
                except Exception:
                    pass

                try:
                    driver.find_element(
                        By.XPATH, "//input[@placeholder='Üretici parça kodu']"
                    ).send_keys(self.clean_val(pn))
                except Exception:
                    pass

                try:
                    driver.find_element(By.XPATH, "//input[@type='number']").send_keys(str(price))
                except Exception:
                    pass

                try:
                    curr_sel = driver.find_element(By.XPATH, "//option[text()='TRY']/..")
                    Select(curr_sel).select_by_visible_text(currency)
                except Exception:
                    pass

                try:
                    brand_sel = driver.find_element(
                        By.XPATH, f"//option[contains(@value, '{target_brand.lower()}')]/.."
                    )
                    Select(brand_sel).select_by_value(f"brand_{target_brand.lower()}")
                except Exception:
                    pass

                try:
                    cat_sel = wait.until(
                        EC.presence_of_element_located(
                            (By.XPATH, f"//option[@value='{cat_val}']/..")
                        )
                    )
                    Select(cat_sel).select_by_value(cat_val)
                except Exception:
                    pass

                # Kısa açıklama
                try:
                    short_box = wait.until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//textarea[contains(@class, 'min-h-24')]")
                        )
                    )
                    short_box.clear()
                    short_box.send_keys(custom_short)
                except Exception:
                    pass

                time.sleep(0.5)

                # Ürünü oluştur
                try:
                    create_btn = wait.until(
                        EC.element_to_be_clickable(
                            (By.XPATH, "//button[contains(., 'Ürünü Oluştur')]")
                        )
                    )
                    create_btn.click()
                    wait.until(EC.url_contains("/admin/urunler/prod_"))
                    self.log_msg("Ürün oluşturuldu, detay sayfasına geçildi.")
                except Exception as e:
                    self.log_msg(f"[Hata] Ürün oluşturma hatası: {e}")
                    continue

                time.sleep(1.5)

                # Uzun açıklama
                if long_desc:
                    try:
                        long_box = wait.until(
                            EC.presence_of_element_located(
                                (By.XPATH, "//textarea[contains(@placeholder, 'Ürün açıklaması')]")
                            )
                        )
                        long_box.clear()
                        long_box.send_keys(long_desc)
                    except Exception:
                        pass

                # Genel kaydet
                try:
                    gen_save = wait.until(
                        EC.presence_of_element_located(
                            (
                                By.XPATH,
                                "//button[normalize-space(text())='save Kaydet' or (contains(., 'Kaydet') and not(contains(., 'Fiyatı')) and not(contains(., 'Filtreleri')))]",
                            )
                        )
                    )
                    driver.execute_script("arguments[0].click();", gen_save)
                    time.sleep(1)
                except Exception:
                    pass

                # Fiyatı kaydet
                try:
                    price_save = wait.until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//button[contains(., 'Fiyatı Kaydet')]")
                        )
                    )
                    driver.execute_script("arguments[0].click();", price_save)
                    time.sleep(1)
                except Exception:
                    pass

                # Teknik özellikler
                specs = [
                    "ÇALIŞMA ŞEKLİ",
                    "BAĞLANTI BOYU",
                    "GÖVDE MALZEMESİ",
                    "IMPELLER MALZEMESİ",
                    "BAĞLANTI ÇAPI",
                    "SIVI ÇALIŞMA SICAKLIĞI",
                    "MOTOR GÜCÜ VE ELEKTRİK BAĞLANTISI",
                ]

                try:
                    added_cnt = 0
                    for s_title in specs:
                        s_key = s_title.replace("I", "ı").replace("İ", "i").lower()
                        val = r_dict.get(s_key)
                        if pd.notna(val) and str(val).strip():
                            add_btn = wait.until(
                                EC.presence_of_element_located(
                                    (By.XPATH, "//button[contains(., 'Özellik Ekle')]")
                                )
                            )
                            driver.execute_script("arguments[0].click();", add_btn)
                            time.sleep(0.4)

                            t_inputs = driver.find_elements(
                                By.XPATH, "//input[@placeholder='Örn. Güç']"
                            )
                            d_inputs = driver.find_elements(
                                By.XPATH, "//input[@placeholder='Örn. 0.55 kW']"
                            )

                            if t_inputs and d_inputs:
                                t_inputs[-1].send_keys(s_title)
                                d_inputs[-1].send_keys(self.clean_val(val))
                                added_cnt += 1
                                time.sleep(0.2)

                    if added_cnt > 0:
                        time.sleep(3)
                        spec_save_xpath = "//h2[contains(., 'Teknik Özellikler')]/ancestor::section//button[contains(@class, 'bg-secondary-container') and contains(., 'Kaydet')]"
                        spec_btns = driver.find_elements(By.XPATH, spec_save_xpath)
                        if not spec_btns:
                            spec_btns = driver.find_elements(
                                By.XPATH,
                                "//button[contains(@class, 'bg-secondary-container') and contains(., 'Kaydet')]",
                            )

                        if spec_btns:
                            driver.execute_script("arguments[0].click();", spec_btns[-1])
                            self.log_msg("  -> Teknik özellikler kaydedildi.")
                            time.sleep(1.5)
                except Exception as e:
                    self.log_msg(f"[Uyarı] Teknik özellik ekleme uyarısı: {e}")

                # Filtreleri uygula
                self.apply_filters(driver, wait, filters)

                # Varsayılan görseli temizle
                try:
                    d_btns = driver.find_elements(By.XPATH, "//button[@title='Sil']")
                    for db in d_btns:
                        driver.execute_script("arguments[0].click();", db)
                        time.sleep(0.4)
                except Exception:
                    pass

                # Görselleri yükle
                if images:
                    try:
                        file_in = wait.until(
                            EC.presence_of_element_located(
                                (By.XPATH, "//input[@type='file' and contains(@accept, 'image')]")
                            )
                        )
                        file_in.send_keys("\n".join(images))
                        self.log_msg(f"  -> {len(images)} adet görsel yüklendi.")
                        time.sleep(2)
                    except Exception as e:
                        self.log_msg(f"[Uyarı] Görsel yükleme hatası: {e}")

                # Durumu aktif yap
                try:
                    st_sel = wait.until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//select[option[@value='active']]")
                        )
                    )
                    Select(st_sel).select_by_value("active")
                    time.sleep(0.3)

                    upd_btn = driver.find_element(
                        By.XPATH,
                        "//button[contains(normalize-space(), 'Durumu Güncelle') and contains(@class, 'bg-primary')]",
                    )
                    driver.execute_script("arguments[0].click();", upd_btn)
                    self.log_msg("  -> Ürün durumu 'Aktif' olarak güncellendi.")
                    time.sleep(1)
                except Exception as e:
                    self.log_msg(f"[Uyarı] Durum güncelleme hatası: {e}")

                self.log_msg(f"İlan tamamlandı ({row_idx}/{total}): {title}\n" + "-" * 35)
                time.sleep(1.5)

            self.log_msg("Tüm işlemler başarıyla tamamlandı.")

        except Exception as e:
            self.log_msg(f"[Kritik Hata]: {str(e)}")
        finally:
            self.is_running = False


if __name__ == "__main__":
    root = tk.Tk()
    app = GNRBotApp(root)
    root.mainloop()
