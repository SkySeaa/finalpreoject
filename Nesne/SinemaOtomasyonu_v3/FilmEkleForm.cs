using System.Data;
using System.Drawing;
using System.Windows.Forms;
using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.Models;

namespace SinemaOtomasyonu.Forms
{
    /// <summary>Film ekleme / güncelleme formu. filmId null ise ekleme yapar.</summary>
    public class FilmEkleForm : Form
    {
        private readonly int? _filmId;
        private TextBox txtAd, txtTur;
        private NumericUpDown nudSure, nudYas;
        private ComboBox cmbFormat;

        public FilmEkleForm(int? filmId)
        {
            _filmId = filmId;
            Text = filmId == null ? "Yeni Film" : "Film Güncelle";
            Size = new Size(380, 330);
            StartPosition = FormStartPosition.CenterParent;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;

            Satir("Film adı:", 15, txtAd = new TextBox { Width = 220 });
            Satir("Süre (dk):", 55, nudSure = new NumericUpDown { Width = 100, Minimum = 0, Maximum = 600, Value = 90 });
            Satir("Tür:", 95, txtTur = new TextBox { Width = 220 });
            Satir("Format:", 135, cmbFormat = new ComboBox { Width = 120, DropDownStyle = ComboBoxStyle.DropDownList });
            FormatlariYukle();
            Satir("Yaş sınırı:", 175, nudYas = new NumericUpDown { Width = 100, Minimum = 0, Maximum = 21 });

            var btnKaydet = new Button { Text = "Kaydet", Location = new Point(110, 225), Size = new Size(90, 32) };
            btnKaydet.Click += BtnKaydet_Click;
            var btnIptal = new Button { Text = "İptal", Location = new Point(210, 225), Size = new Size(90, 32), DialogResult = DialogResult.Cancel };
            Controls.Add(btnKaydet); Controls.Add(btnIptal);

            if (filmId != null) Yukle();
        }

        private void FormatlariYukle()
        {
            try
            {
                var dt = VeriTabani.ExecuteQuery("SELECT FormatAd FROM FormatTarifeleri ORDER BY FormatTarifeId");
                foreach (DataRow r in dt.Rows)
                    cmbFormat.Items.Add(r["FormatAd"].ToString());
            }
            catch
            {
                // Veritabanı bağlantısı yoksa varsayılan formatlar kullanılır
            }

            if (cmbFormat.Items.Count == 0)
                cmbFormat.Items.AddRange(new object[] { "2D", "3D", "IMAX" });

            cmbFormat.SelectedIndex = 0;
        }

        private void Satir(string etiket, int y, Control c)
        {
            Controls.Add(new Label { Text = etiket, Location = new Point(15, y + 4), AutoSize = true });
            c.Location = new Point(110, y);
            Controls.Add(c);
        }

        private void Yukle()
        {
            var dt = VeriTabani.ExecuteQuery("SELECT * FROM Filmler WHERE FilmId=@id", VeriTabani.P("@id", _filmId));
            if (dt.Rows.Count == 0) return;
            var r = dt.Rows[0];
            txtAd.Text = r["Ad"].ToString();
            nudSure.Value = Convert.ToInt32(r["Sure"]);
            txtTur.Text = r["Tur"].ToString();
            cmbFormat.SelectedItem = r["Format"].ToString();
            nudYas.Value = Convert.ToInt32(r["YasSiniri"]);
        }

        private void BtnKaydet_Click(object sender, EventArgs e)
        {
            try
            {
                // Kurucudaki doğrulama geçersiz veride ArgumentException fırlatır
                var film = new Film(txtAd.Text, (int)nudSure.Value, txtTur.Text,
                                    cmbFormat.SelectedItem?.ToString(), (int)nudYas.Value);

                if (_filmId == null)
                {
                    VeriTabani.ExecuteNonQuery(
                        "INSERT INTO Filmler (Ad, Sure, Tur, Format, YasSiniri) VALUES (@ad,@sure,@tur,@fmt,@yas)",
                        VeriTabani.P("@ad", film.Ad), VeriTabani.P("@sure", film.Sure), VeriTabani.P("@tur", film.Tur),
                        VeriTabani.P("@fmt", film.Format), VeriTabani.P("@yas", film.YasSiniri));
                    VeriTabani.LogYaz("FilmEkle", $"{film.Ad} ({film.Format}) eklendi.");
                }
                else
                {
                    VeriTabani.ExecuteNonQuery(
                        "UPDATE Filmler SET Ad=@ad, Sure=@sure, Tur=@tur, Format=@fmt, YasSiniri=@yas WHERE FilmId=@id",
                        VeriTabani.P("@ad", film.Ad), VeriTabani.P("@sure", film.Sure), VeriTabani.P("@tur", film.Tur),
                        VeriTabani.P("@fmt", film.Format), VeriTabani.P("@yas", film.YasSiniri), VeriTabani.P("@id", _filmId));
                    VeriTabani.LogYaz("FilmGuncelle", $"{film.Ad} (FilmId: {_filmId}) güncellendi.");
                }
                DialogResult = DialogResult.OK;
                Close();
            }
            catch (ArgumentException ex)
            {
                MessageBox.Show(ex.Message, "Geçersiz Veri", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanı hatası:\n" + ex.Message, "Hata", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}
