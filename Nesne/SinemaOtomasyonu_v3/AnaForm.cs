using System;
using System.Drawing;
using System.Windows.Forms;
using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.UI;

namespace SinemaOtomasyonu.Forms
{
    public class AnaForm : Form
    {
        public AnaForm()
        {
            Text = "Sinema Bilet ve Salon Yönetimi";
            Size = new Size(410, 485);
            StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;

            var baslik = new Label
            {
                Text = "SİNEMA OTOMASYONU",
                Font = new Font("Segoe UI", 15, FontStyle.Bold),
                AutoSize = false,
                TextAlign = ContentAlignment.MiddleCenter,
                Location = new Point(20, 22),
                Size = new Size(354, 38)
            };

            Controls.Add(baslik);
            Controls.Add(Dugme("Film Yönetimi", 74, () => SayfaGezgini.Git(this, SayfaTuru.Filmler), birincil: true));
            Controls.Add(Dugme("Salon Yönetimi", 128, () => SayfaGezgini.Git(this, SayfaTuru.Salonlar)));
            Controls.Add(Dugme("Seans Yönetimi", 182, () => SayfaGezgini.Git(this, SayfaTuru.Seanslar)));
            Controls.Add(Dugme("Bilet Satışı / Koltuk Seçimi", 236, () => SayfaGezgini.Git(this, SayfaTuru.BiletSatis), birincil: true));
            Controls.Add(Dugme("Büfe / Menü Listesi", 290, () => TabloGoster("Büfe / Menü Ürünleri", VeriTabani.BufeUrunleriGetir)));
            Controls.Add(Dugme("Sistem İşlem Logları", 344, () => TabloGoster("Sistem İşlem Logları", VeriTabani.LoglariGetir)));

            Tema.FormuSusle(this, "Ana Menü", ustBarEkle: false);
        }

        protected override void OnVisibleChanged(EventArgs e)
        {
            base.OnVisibleChanged(e);
            if (Visible)
                Tema.YenidenUygula(this);
        }

        private Button Dugme(string metin, int y, Action islem, bool birincil = false)
        {
            var b = new Button
            {
                Text = metin,
                Location = new Point(62, y),
                Size = new Size(270, 42),
                Tag = birincil ? "Birincil" : "Ikincil",
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold)
            };
            b.Click += (s, e) => islem();
            return b;
        }

        private static void TabloGoster(string baslik, Func<System.Data.DataTable> sorgu)
        {
            try
            {
                using var frm = new Form
                {
                    Text = baslik,
                    Size = new Size(760, 420),
                    StartPosition = FormStartPosition.CenterParent
                };
                var dgv = new DataGridView
                {
                    Dock = DockStyle.Fill,
                    ReadOnly = true,
                    AllowUserToAddRows = false,
                    AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill,
                    DataSource = sorgu()
                };
                frm.Controls.Add(dgv);
                Tema.FormuSusle(frm, baslik, ustBarEkle: false);
                frm.ShowDialog();
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanı hatası:\n" + ex.Message, "Hata", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}