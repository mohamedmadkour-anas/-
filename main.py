import os, json, base64, hashlib, shutil, time
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.image import Image
from kivy.uix.videoplayer import VideoPlayer
from kivy.utils import platform

# محرك تشفير يدعم النصوص والملفات (صور وفيديو) بتوافق 100% مع أندرويد
class FastCrypto:
    def __init__(self, master_key):
        self.key = hashlib.sha256(master_key.encode()).digest()

    def _xor_bytes(self, data):
        k_len = len(self.key)
        return bytes([b ^ self.key[i % k_len] for i, b in enumerate(data)])

    def encrypt(self, text):
        enc = self._xor_bytes(text.encode('utf-8'))
        return base64.urlsafe_b64encode(enc).decode('utf-8')

    def decrypt(self, token):
        enc = base64.urlsafe_b64decode(token.encode('utf-8'))
        return self._xor_bytes(enc).decode('utf-8')

    def encrypt_file(self, src_path, dest_path):
        with open(src_path, "rb") as f:
            data = f.read()
        with open(dest_path, "wb") as f:
            f.write(self._xor_bytes(data))

    def decrypt_file(self, src_path, dest_path):
        with open(src_path, "rb") as f:
            data = f.read()
        with open(dest_path, "wb") as f:
            f.write(self._xor_bytes(data))

DATA_FILE = "vault_android9.json"
MEDIA_DIR = "vault_media"
TEMP_DIR = "vault_temp"

os.makedirs(MEDIA_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

crypto = FastCrypto("SuperSecretMasterKey2026")
DEFAULT_PAT = list((1, 2, 3, 5, 7, 8, 9))

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("photos", {})
            data.setdefault("videos", {})
            return data
    return {
        "pin": crypto.encrypt("1234"),
        "pattern": DEFAULT_PAT,
        "passwords": {},
        "notes": {},
        "photos": {},
        "videos": {}
    }

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=4)

def clean_temp():
    for f in os.listdir(TEMP_DIR):
        try:
            os.remove(os.path.join(TEMP_DIR, f))
        except Exception:
            pass

vault = load_data()

class LockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selected = []
        root = BoxLayout(orientation='vertical', padding=20, spacing=15)
        self.msg = Label(text="System Locked\nConnect Dots to Unlock", font_size='20sp', halign='center', size_hint=(1, 0.2))
        root.add_widget(self.msg)

        grid = GridLayout(cols=3, spacing=15, size_hint=(1, 0.6))
        self.btns = {}
        for i in range(1, 10):
            b = Button(text="●", font_size='28sp', background_color=(0.3, 0.3, 0.4, 1))
            b.dot_id = i
            b.bind(on_press=self.on_dot)
            self.btns[i] = b
            grid.add_widget(b)
        root.add_widget(grid)

        rst = Button(text="Reset Pattern", size_hint=(1, 0.15), background_color=(0.9, 0.3, 0.3, 1))
        rst.bind(on_press=self.reset_pad)
        root.add_widget(rst)
        self.add_widget(root)

    def on_dot(self, inst):
        nid = inst.dot_id
        if nid not in self.selected:
            self.selected.append(nid)
            inst.background_color = (0.2, 0.85, 0.4, 1)
            target = vault.get("pattern", DEFAULT_PAT)
            if self.selected == target:
                self.reset_pad(None)
                self.manager.current = 'main'
            elif len(self.selected) >= len(target):
                self.msg.text = "Wrong Pattern! Try Again"
                self.reset_pad(None)

    def reset_pad(self, inst):
        self.selected.clear()
        for b in self.btns.values():
            b.background_color = (0.3, 0.3, 0.4, 1)

class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', padding=8, spacing=6)

        lock_btn = Button(text="Lock App Now", size_hint=(1, 0.08), background_color=(0.9, 0.2, 0.2, 1))
        lock_btn.bind(on_press=self.lock_now)
        root.add_widget(lock_btn)

        tabs = TabbedPanel(do_default_tab=False, tab_width=72)

        # --- Tab 1: Accounts ---
        t1 = TabbedPanelItem(text="Accounts", font_size='12sp')
        b1 = BoxLayout(orientation='vertical', padding=10, spacing=8)
        self.acc_site = TextInput(hint_text="Account / Website Name", multiline=False, size_hint=(1, 0.15))
        self.acc_pass = TextInput(hint_text="Account Password", password=True, multiline=False, size_hint=(1, 0.15))
        save_a = Button(text="Encrypt & Save Account", size_hint=(1, 0.15), background_color=(0.2, 0.6, 0.9, 1))
        save_a.bind(on_press=self.save_account)

        self.acc_pin = TextInput(hint_text="Enter PIN to View", password=True, multiline=False, size_hint=(1, 0.15))
        show_a = Button(text="Show Accounts", size_hint=(1, 0.15), background_color=(0.2, 0.8, 0.4, 1))
        show_a.bind(on_press=self.view_accounts)

        self.acc_out = Label(text="", size_hint=(1, 0.25), halign='left', valign='top')
        b1.add_widget(self.acc_site); b1.add_widget(self.acc_pass); b1.add_widget(save_a)
        b1.add_widget(self.acc_pin); b1.add_widget(show_a); b1.add_widget(self.acc_out)
        t1.add_widget(b1)

        # --- Tab 2: Notes ---
        t2 = TabbedPanelItem(text="Notes", font_size='12sp')
        b2 = BoxLayout(orientation='vertical', padding=10, spacing=8)
        self.n_title = TextInput(hint_text="Note Title", multiline=False, size_hint=(1, 0.15))
        self.n_body = TextInput(hint_text="Write Secret Note...", multiline=True, size_hint=(1, 0.25))
        save_n = Button(text="Encrypt & Save Note", size_hint=(1, 0.15), background_color=(0.2, 0.6, 0.9, 1))
        save_n.bind(on_press=self.save_note)

        self.n_pin = TextInput(hint_text="Enter PIN to Read Notes", password=True, multiline=False, size_hint=(1, 0.15))
        show_n = Button(text="Read Notes", size_hint=(1, 0.15), background_color=(0.2, 0.8, 0.4, 1))
        show_n.bind(on_press=self.view_notes)

        self.n_out = Label(text="", size_hint=(1, 0.2))
        b2.add_widget(self.n_title); b2.add_widget(self.n_body); b2.add_widget(save_n)
        b2.add_widget(self.n_pin); b2.add_widget(show_n); b2.add_widget(self.n_out)
        t2.add_widget(b2)

        # --- Tab 3: Photos ---
        t3 = TabbedPanelItem(text="Photos", font_size='12sp')
        b3 = BoxLayout(orientation='vertical', padding=10, spacing=8)
        add_photo_btn = Button(text="+ Add & Encrypt Photo", size_hint=(1, 0.14), background_color=(0.2, 0.6, 0.9, 1))
        add_photo_btn.bind(on_press=lambda x: self.open_file_picker("photos"))

        self.photo_pin = TextInput(hint_text="Enter PIN to Unlock Photos", password=True, multiline=False, size_hint=(1, 0.14))
        show_photos_btn = Button(text="Show Encrypted Photos", size_hint=(1, 0.14), background_color=(0.2, 0.8, 0.4, 1))
        show_photos_btn.bind(on_press=self.list_photos)

        self.photo_status = Label(text="Select a photo to hide & encrypt", size_hint=(1, 0.1))
        self.photo_scroll = ScrollView(size_hint=(1, 0.48))
        self.photo_list_box = BoxLayout(orientation='vertical', spacing=6, size_hint_y=None)
        self.photo_list_box.bind(minimum_height=self.photo_list_box.setter('height'))
        self.photo_scroll.add_widget(self.photo_list_box)

        b3.add_widget(add_photo_btn); b3.add_widget(self.photo_pin)
        b3.add_widget(show_photos_btn); b3.add_widget(self.photo_status); b3.add_widget(self.photo_scroll)
        t3.add_widget(b3)

        # --- Tab 4: Videos ---
        t4 = TabbedPanelItem(text="Videos", font_size='12sp')
        b4 = BoxLayout(orientation='vertical', padding=10, spacing=8)
        add_vid_btn = Button(text="+ Add & Encrypt Video", size_hint=(1, 0.14), background_color=(0.2, 0.6, 0.9, 1))
        add_vid_btn.bind(on_press=lambda x: self.open_file_picker("videos"))

        self.vid_pin = TextInput(hint_text="Enter PIN to Unlock Videos", password=True, multiline=False, size_hint=(1, 0.14))
        show_vids_btn = Button(text="Show Encrypted Videos", size_hint=(1, 0.14), background_color=(0.2, 0.8, 0.4, 1))
        show_vids_btn.bind(on_press=self.list_videos)

        self.vid_status = Label(text="Select a video to hide & encrypt", size_hint=(1, 0.1))
        self.vid_scroll = ScrollView(size_hint=(1, 0.48))
        self.vid_list_box = BoxLayout(orientation='vertical', spacing=6, size_hint_y=None)
        self.vid_list_box.bind(minimum_height=self.vid_list_box.setter('height'))
        self.vid_scroll.add_widget(self.vid_list_box)

        b4.add_widget(add_vid_btn); b4.add_widget(self.vid_pin)
        b4.add_widget(show_vids_btn); b4.add_widget(self.vid_status); b4.add_widget(self.vid_scroll)
        t4.add_widget(b4)

        # --- Tab 5: Settings ---
        t5 = TabbedPanelItem(text="Settings", font_size='12sp')
        b5 = BoxLayout(orientation='vertical', padding=10, spacing=8)
        self.old_p = TextInput(hint_text="Current PIN", password=True, multiline=False, size_hint=(1, 0.15))
        self.new_p = TextInput(hint_text="New PIN (4+ digits)", password=True, multiline=False, size_hint=(1, 0.15))
        chg_p = Button(text="Update PIN", size_hint=(1, 0.15), background_color=(0.9, 0.6, 0.1, 1))
        chg_p.bind(on_press=self.update_pin)

        self.pat_in = TextInput(hint_text="New Pattern (e.g. 1 4 7 8 9)", multiline=False, size_hint=(1, 0.15))
        chg_pat = Button(text="Update Pattern", size_hint=(1, 0.15), background_color=(0.3, 0.7, 0.9, 1))
        chg_pat.bind(on_press=self.update_pattern)

        self.set_out = Label(text="", size_hint=(1, 0.25))
        b5.add_widget(self.old_p); b5.add_widget(self.new_p); b5.add_widget(chg_p)
        b5.add_widget(self.pat_in); b5.add_widget(chg_pat); b5.add_widget(self.set_out)
        t5.add_widget(b5)

        tabs.add_widget(t1); tabs.add_widget(t2); tabs.add_widget(t3); tabs.add_widget(t4); tabs.add_widget(t5)
        root.add_widget(tabs)
        self.add_widget(root)

    def lock_now(self, inst):
        clean_temp()
        self.photo_list_box.clear_widgets()
        self.vid_list_box.clear_widgets()
        self.photo_pin.text = ""
        self.vid_pin.text = ""
        self.manager.current = 'lock'

    def get_pin(self):
        return crypto.decrypt(vault["pin"])

    # --- Accounts & Notes Logic ---
    def save_account(self, inst):
        if self.acc_site.text and self.acc_pass.text:
            vault["passwords"][self.acc_site.text] = crypto.encrypt(self.acc_pass.text)
            save_data(vault)
            self.acc_site.text = self.acc_pass.text = ""
            self.acc_out.text = "Account Encrypted & Saved!"

    def view_accounts(self, inst):
        if self.acc_pin.text != self.get_pin():
            self.acc_out.text = "Incorrect PIN!"
            return
        res = [f"{k} -> {crypto.decrypt(v)}" for k, v in vault["passwords"].items()]
        self.acc_out.text = "\n".join(res) if res else "No accounts saved."

    def save_note(self, inst):
        if self.n_title.text and self.n_body.text:
            vault["notes"][self.n_title.text] = crypto.encrypt(self.n_body.text)
            save_data(vault)
            self.n_title.text = self.n_body.text = ""
            self.n_out.text = "Note Encrypted & Saved!"

    def view_notes(self, inst):
        if self.n_pin.text != self.get_pin():
            self.n_out.text = "Incorrect PIN!"
            return
        res = [f"[{k}]: {crypto.decrypt(v)}" for k, v in vault["notes"].items()]
        self.n_out.text = "\n".join(res) if res else "No notes saved."

    # --- Media Picker & Encryption Logic ---
    def open_file_picker(self, media_type):
        start_path = "/storage/emulated/0" if platform == "android" and os.path.exists("/storage/emulated/0") else os.path.expanduser("~")
        filters = ["*.png", "*.jpg", "*.jpeg", "*.webp"] if media_type == "photos" else ["*.mp4", "*.mkv", "*.avi", "*.mov", "*.3gp"]

        box = BoxLayout(orientation='vertical', spacing=8, padding=8)
        fc = FileChooserIconView(path=start_path, filters=filters)
        btns = BoxLayout(size_hint=(1, 0.12), spacing=8)
        select_btn = Button(text="Encrypt Selected", background_color=(0.2, 0.8, 0.4, 1))
        cancel_btn = Button(text="Cancel", background_color=(0.9, 0.3, 0.3, 1))
        btns.add_widget(select_btn); btns.add_widget(cancel_btn)
        box.add_widget(fc); box.add_widget(btns)

        popup = Popup(title=f"Select {media_type[:-1].title()}", content=box, size_hint=(0.95, 0.9))
        cancel_btn.bind(on_press=popup.dismiss)

        def on_select(inst):
            if fc.selection:
                src = fc.selection[0]
                orig_name = os.path.basename(src)
                enc_name = f"{int(time.time())}_{orig_name}.enc"
                dest = os.path.join(MEDIA_DIR, enc_name)
                try:
                    crypto.encrypt_file(src, dest)
                    vault[media_type][orig_name] = enc_name
                    save_data(vault)
                    if media_type == "photos":
                        self.photo_status.text = f"Encrypted: {orig_name}"
                    else:
                        self.vid_status.text = f"Encrypted: {orig_name}"
                except Exception as e:
                    if media_type == "photos":
                        self.photo_status.text = f"Error: {str(e)}"
                    else:
                        self.vid_status.text = f"Error: {str(e)}"
                popup.dismiss()

        select_btn.bind(on_press=on_select)
        popup.open()

    def list_photos(self, inst):
        self.photo_list_box.clear_widgets()
        if self.photo_pin.text != self.get_pin():
            self.photo_status.text = "Incorrect PIN!"
            return
        items = vault.get("photos", {})
        if not items:
            self.photo_status.text = "No encrypted photos found."
            return
        self.photo_status.text = f"Total Photos: {len(items)}"
        for name, enc_file in list(items.items()):
            row = BoxLayout(size_hint_y=None, height=45, spacing=5)
            view_b = Button(text=f"View: {name[:18]}", size_hint_x=0.72, background_color=(0.2, 0.6, 0.9, 1))
            del_b = Button(text="Del", size_hint_x=0.28, background_color=(0.9, 0.3, 0.3, 1))
            view_b.bind(on_press=lambda x, n=name, ef=enc_file: self.preview_media(n, ef, "photos"))
            del_b.bind(on_press=lambda x, n=name, ef=enc_file: self.delete_media(n, ef, "photos"))
            row.add_widget(view_b); row.add_widget(del_b)
            self.photo_list_box.add_widget(row)

    def list_videos(self, inst):
        self.vid_list_box.clear_widgets()
        if self.vid_pin.text != self.get_pin():
            self.vid_status.text = "Incorrect PIN!"
            return
        items = vault.get("videos", {})
        if not items:
            self.vid_status.text = "No encrypted videos found."
            return
        self.vid_status.text = f"Total Videos: {len(items)}"
        for name, enc_file in list(items.items()):
            row = BoxLayout(size_hint_y=None, height=45, spacing=5)
            view_b = Button(text=f"Play: {name[:18]}", size_hint_x=0.72, background_color=(0.2, 0.6, 0.9, 1))
            del_b = Button(text="Del", size_hint_x=0.28, background_color=(0.9, 0.3, 0.3, 1))
            view_b.bind(on_press=lambda x, n=name, ef=enc_file: self.preview_media(n, ef, "videos"))
            del_b.bind(on_press=lambda x, n=name, ef=enc_file: self.delete_media(n, ef, "videos"))
            row.add_widget(view_b); row.add_widget(del_b)
            self.vid_list_box.add_widget(row)

    def preview_media(self, orig_name, enc_file, media_type):
        enc_path = os.path.join(MEDIA_DIR, enc_file)
        if not os.path.exists(enc_path):
            return
        temp_path = os.path.join(TEMP_DIR, orig_name)
        crypto.decrypt_file(enc_path, temp_path)

        box = BoxLayout(orientation='vertical', spacing=8, padding=8)
        if media_type == "photos":
            viewer = Image(source=temp_path, allow_stretch=True, keep_ratio=True)
        else:
            viewer = VideoPlayer(source=temp_path, state='play')

        close_btn = Button(text="Close & Re-Lock", size_hint=(1, 0.12), background_color=(0.9, 0.2, 0.2, 1))
        box.add_widget(viewer); box.add_widget(close_btn)

        popup = Popup(title=orig_name, content=box, size_hint=(0.95, 0.9))

        def close_and_wipe(inst):
            if media_type == "videos":
                viewer.state = 'stop'
            popup.dismiss()
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass

        close_btn.bind(on_press=close_and_wipe)
        popup.bind(on_dismiss=lambda x: clean_temp())
        popup.open()

    def delete_media(self, orig_name, enc_file, media_type):
        enc_path = os.path.join(MEDIA_DIR, enc_file)
        if os.path.exists(enc_path):
            os.remove(enc_path)
        vault[media_type].pop(orig_name, None)
        save_data(vault)
        if media_type == "photos":
            self.list_photos(None)
        else:
            self.list_videos(None)

    # --- Settings Logic ---
    def update_pin(self, inst):
        if self.old_p.text != self.get_pin():
            self.set_out.text = "Current PIN is wrong!"
        elif len(self.new_p.text) < 4:
            self.set_out.text = "PIN must be at least 4 digits!"
        else:
            vault["pin"] = crypto.encrypt(self.new_p.text)
            save_data(vault)
            self.old_p.text = self.new_p.text = ""
            self.set_out.text = "PIN Updated Successfully!"

    def update_pattern(self, inst):
        if self.old_p.text != self.get_pin():
            self.set_out.text = "Enter Current PIN above first!"
            return
        try:
            pts = [int(x) for x in self.pat_in.text.split()]
            if len(pts) < 4 or any(x < 1 or x > 9 for x in pts):
                self.set_out.text = "Enter 4+ numbers between 1 and 9!"
                return
            vault["pattern"] = pts
            save_data(vault)
            self.pat_in.text = ""
            self.set_out.text = "Pattern Updated Successfully!"
        except Exception:
            self.set_out.text = "Invalid format! Use spaces (e.g. 1 4 7 8)"

class VaultAndroidApp(App):
    def build(self):
        if platform == 'android':
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                    Permission.READ_MEDIA_IMAGES,
                    Permission.READ_MEDIA_VIDEO
                ])
            except Exception:
                pass
        sm = ScreenManager()
        sm.add_widget(LockScreen(name='lock'))
        sm.add_widget(MainScreen(name='main'))
        return sm

    def on_stop(self):
        clean_temp()

if __name__ == '__main__':
    VaultAndroidApp().run()
