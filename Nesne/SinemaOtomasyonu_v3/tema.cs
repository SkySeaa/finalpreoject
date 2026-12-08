using System;
using System.Drawing;
using System.Windows.Forms;

namespace SinemaOtomasyonu.UI
{
    public enum TemaModu
    {
        Gece,
        Aydinlik
    }

    public sealed class RenkPaleti
    {
        public Color Zemin { get; init; }
        public Color Kart { get; init; }
        public Color UstBar { get; init; }
        public Color Kenarlik { get; init; }
        public Color MorVurgu { get; init; }
        public Color MorHover { get; init; }
        public Color MorYumusak { get; init; }
        public Color YaziAna { get; init; }
        public Color YaziIkincil { get; init; }
        public Color PasifTuşZemin { get; init; }
        public Color PasifTuşYazi { get; init; }
    }

    public static class Tema
    {
        public const int UstBarYuksekligi = 54;
        private const int IcerikKaydirmaY = UstBarYuksekligi + 6;

        public static TemaModu AktifMod { get; private set; } = TemaModu.Gece;

        public static readonly RenkPaleti GecePaleti = new()
        {
            Zemin = Color.FromArgb(15, 23, 42),
            Kart = Color.FromArgb(30, 41, 59),
            UstBar = Color.FromArgb(20, 27, 45),
            Kenarlik = Color.FromArgb(91, 66, 154),
            MorVurgu = Color.FromArgb(124, 58, 237),
            MorHover = Color.FromArgb(139, 92, 246),
            MorYumusak = Color.FromArgb(46, 32, 78),
            YaziAna = Color.FromArgb(241, 245, 249),
            YaziIkincil = Color.FromArgb(167, 139, 250),
            PasifTuşZemin = Color.FromArgb(24, 32, 50),
            PasifTuşYazi = Color.FromArgb(100, 116, 139)
        };

        public static readonly RenkPaleti AydinlikPaleti = new()
        {
            Zemin = Color.FromArgb(244, 245, 247),
            Kart = Color.FromArgb(255, 255, 255),
            UstBar = Color.FromArgb(237, 233, 254),
            Kenarlik = Color.FromArgb(167, 139, 250),
            MorVurgu = Color.FromArgb(109, 40, 217),
            MorHover = Color.FromArgb(124, 58, 237),
            MorYumusak = Color.FromArgb(221, 214, 254),
            YaziAna = Color.FromArgb(27, 36, 49),
            YaziIkincil = Color.FromArgb(109, 40, 217),
            PasifTuşZemin = Color.FromArgb(235, 237, 242),
            PasifTuşYazi = Color.FromArgb(148, 163, 184)
        };

        public static RenkPaleti AktifPalet =>
            AktifMod == TemaModu.Gece ? GecePaleti : AydinlikPaleti;

        public static void ModAyarla(TemaModu mod)
        {
            AktifMod = mod;
            foreach (Form openForm in Application.OpenForms)
            {
                if (!openForm.IsDisposed)
                    YenidenUygula(openForm);
            }
        }

        public static void EkranOrtasinaAl(Form frm)
        {
            if (frm == null || frm.IsDisposed) return;
            frm.StartPosition = FormStartPosition.Manual;
            Rectangle alan = Screen.FromControl(frm).WorkingArea;
            int x = alan.Left + Math.Max(0, (alan.Width - frm.Width) / 2);
            int y = alan.Top + Math.Max(0, (alan.Height - frm.Height) / 2);
            frm.Location = new Point(x, y);
        }

        public static void FormuSusle(Form frm, string sayfaBasligi, bool ustBarEkle = true, bool ortadaTut = true)
        {
            frm.Tag = sayfaBasligi;

            if (ustBarEkle && frm.Controls["pnlUstNav"] == null)
            {
                // Üst bar eklenmeden önce mevcut kontrolleri aşağı kaydır ve form yüksekliğini büyüt
                foreach (Control c in frm.Controls)
                {
                    if (c.Dock == DockStyle.None)
                        c.Top += IcerikKaydirmaY;
                }

                // Alt kısımda taşma veya kapanma olmasın diye formu güvenli yüksekliğe çıkar
                int enAltY = 0;
                foreach (Control c in frm.Controls)
                {
                    if (c.Dock == DockStyle.None && c.Bottom > enAltY)
                        enAltY = c.Bottom;
                }

                int gerekenYukseklik = enAltY + 48;
                if (frm.Height < gerekenYukseklik)
                    frm.Height = gerekenYukseklik;

                UstNavigasyonOlustur(frm, sayfaBasligi);
            }

            if (ortadaTut && frm.Tag is not string)
            {
                // boş
            }

            if (ortadaTut)
            {
                EkranOrtasinaAl(frm);
                frm.Shown -= Form_ShownOrtala;
                frm.Shown += Form_ShownOrtala;
                frm.Resize -= Form_ResizeOrtala;
                frm.Resize += Form_ResizeOrtala;
            }

            YenidenUygula(frm);
        }

        private static void Form_ShownOrtala(object sender, EventArgs e)
        {
            if (sender is Form frm)
                EkranOrtasinaAl(frm);
        }

        private static void Form_ResizeOrtala(object sender, EventArgs e)
        {
            if (sender is Form frm && frm.WindowState == FormWindowState.Normal)
                EkranOrtasinaAl(frm);
        }

        public static void YenidenUygula(Form frm)
        {
            var p = AktifPalet;
            string baslik = frm.Tag as string ?? frm.Text;

            frm.BackColor = p.Zemin;
            frm.ForeColor = p.YaziAna;
            frm.Font = new Font("Segoe UI", 9.5f);

            if (frm.Controls["pnlUstNav"] is Panel bar)
            {
                bar.BackColor = p.UstBar;
                GuncelleNavBar(bar, baslik, p);
            }

            KontrolleriTemala(frm.Controls, p);
        }

        private static void UstNavigasyonOlustur(Form frm, string sayfaBasligi)
        {
            var bar = new Panel
            {
                Name = "pnlUstNav",
                Dock = DockStyle.Top,
                Height = UstBarYuksekligi,
                Padding = new Padding(12, 8, 12, 8)
            };

            var btnGeri = new Button
            {
                Name = "btnNavGeri",
                Text = "← Geri",
                Location = new Point(12, 10),
                Size = new Size(84, 34)
            };
            btnGeri.Click += (s, e) => SayfaGezgini.GeriGit(frm);

            var btnIleri = new Button
            {
                Name = "btnNavIleri",
                Text = "İleri →",
                Location = new Point(102, 10),
                Size = new Size(84, 34)
            };
            btnIleri.Click += (s, e) => SayfaGezgini.IleriGit(frm);

            var btnAnaSayfa = new Button
            {
                Name = "btnNavAnaSayfa",
                Text = "⌂ Ana Sayfa",
                Location = new Point(194, 10),
                Size = new Size(112, 34)
            };
            btnAnaSayfa.Click += (s, e) => SayfaGezgini.AnaSayfayaDon(frm);

            var lblBaslik = new Label
            {
                Name = "lblNavBaslik",
                Text = sayfaBasligi.ToUpperInvariant(),
                AutoSize = false,
                TextAlign = ContentAlignment.MiddleRight,
                Anchor = AnchorStyles.Top | AnchorStyles.Right,
                Location = new Point(Math.Max(316, frm.ClientSize.Width - 346), 10),
                Size = new Size(330, 34),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold)
            };

            bar.Controls.AddRange(new Control[] { btnGeri, btnIleri, btnAnaSayfa, lblBaslik });
            frm.Controls.Add(bar);
            bar.BringToFront();

            GuncelleNavBar(bar, sayfaBasligi, AktifPalet);
        }

        private static void GuncelleNavBar(Panel bar, string baslik, RenkPaleti p)
        {
            if (bar.Controls["btnNavGeri"] is Button geri)
                StilVerNavTus(geri, SayfaGezgini.GeriGidebilirMi, false, p);

            if (bar.Controls["btnNavIleri"] is Button ileri)
                StilVerNavTus(ileri, SayfaGezgini.IleriGidebilirMi, false, p);

            if (bar.Controls["btnNavAnaSayfa"] is Button ana)
                StilVerNavTus(ana, true, true, p);

            if (bar.Controls["lblNavBaslik"] is Label lbl)
            {
                lbl.Text = baslik.ToUpperInvariant();
                lbl.ForeColor = p.YaziIkincil;
            }
        }

        private static void StilVerNavTus(Button btn, bool aktif, bool vurguTus, RenkPaleti p)
        {
            btn.Enabled = aktif;
            btn.FlatStyle = FlatStyle.Flat;
            btn.Font = new Font("Segoe UI", 9f, FontStyle.Bold);
            btn.Cursor = aktif ? Cursors.Hand : Cursors.Default;

            if (!aktif)
            {
                btn.BackColor = p.PasifTuşZemin;
                btn.ForeColor = p.PasifTuşYazi;
                btn.FlatAppearance.BorderColor = p.Kart;
                btn.FlatAppearance.BorderSize = 1;
                return;
            }

            if (vurguTus)
            {
                btn.BackColor = p.MorVurgu;
                btn.ForeColor = Color.White;
                btn.FlatAppearance.BorderColor = p.MorHover;
                btn.FlatAppearance.BorderSize = 1;
                btn.FlatAppearance.MouseOverBackColor = p.MorHover;
            }
            else
            {
                btn.BackColor = p.MorYumusak;
                btn.ForeColor = p.YaziAna;
                btn.FlatAppearance.BorderColor = p.Kenarlik;
                btn.FlatAppearance.BorderSize = 1;
                btn.FlatAppearance.MouseOverBackColor = p.MorVurgu;
            }
        }

        private static void KontrolleriTemala(Control.ControlCollection controls, RenkPaleti p)
        {
            foreach (Control c in controls)
            {
                if (c.Name is "pnlUstNav" or "btnNavGeri" or "btnNavIleri" or "btnNavAnaSayfa" or "lblNavBaslik")
                {
                    if (c.HasChildren) KontrolleriTemala(c.Controls, p);
                    continue;
                }

                if (c is Button btn)
                {
                    btn.FlatStyle = FlatStyle.Flat;
                    btn.Cursor = Cursors.Hand;
                    if (btn.Tag as string == "Birincil")
                    {
                        btn.BackColor = p.MorVurgu;
                        btn.ForeColor = Color.White;
                        btn.FlatAppearance.BorderColor = p.MorHover;
                        btn.FlatAppearance.BorderSize = 1;
                        btn.FlatAppearance.MouseOverBackColor = p.MorHover;
                    }
                    else
                    {
                        btn.BackColor = p.Kart;
                        btn.ForeColor = p.YaziAna;
                        btn.FlatAppearance.BorderColor = p.Kenarlik;
                        btn.FlatAppearance.BorderSize = 1;
                        btn.FlatAppearance.MouseOverBackColor = p.MorYumusak;
                    }
                }
                else if (c is TextBox or NumericUpDown or ComboBox or ListBox)
                {
                    c.BackColor = p.Kart;
                    c.ForeColor = p.YaziAna;
                }
                else if (c is Panel pnl)
                {
                    if (pnl.BorderStyle == BorderStyle.FixedSingle)
                        pnl.BackColor = p.Kart;
                }
                else if (c is DataGridView dgv)
                {
                    dgv.BackgroundColor = p.Kart;
                    dgv.BorderStyle = BorderStyle.None;
                    dgv.EnableHeadersVisualStyles = false;
                    dgv.ColumnHeadersDefaultCellStyle.BackColor = p.MorYumusak;
                    dgv.ColumnHeadersDefaultCellStyle.ForeColor = p.YaziAna;
                    dgv.ColumnHeadersDefaultCellStyle.Font = new Font("Segoe UI", 9.5f, FontStyle.Bold);
                    dgv.DefaultCellStyle.BackColor = p.Kart;
                    dgv.DefaultCellStyle.ForeColor = p.YaziAna;
                    dgv.DefaultCellStyle.SelectionBackColor = p.MorVurgu;
                    dgv.DefaultCellStyle.SelectionForeColor = Color.White;
                    dgv.GridColor = p.Kenarlik;
                }

                if (c.HasChildren)
                    KontrolleriTemala(c.Controls, p);
            }
        }
    }
}