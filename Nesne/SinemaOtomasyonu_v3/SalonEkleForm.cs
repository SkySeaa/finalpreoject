using System.Drawing;
using System.Windows.Forms;
using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.Models;

namespace SinemaOtomasyonu.Forms
{
    /// <summary>Salon tanımlama formu (ad, satır, sütun). Güncellemede yalnızca ad değişir.</summary>
    public class SalonEkleForm : Form
    {
        private readonly int? _salonId;
        private TextBox txtAd;
        private NumericUpDown nudSatir, nudSutun;

        public SalonEkleForm(int? salonId)
        {
            _salonId = salonId;
            Text = salonId == null ? "Yeni Salon" : "Salon Güncelle";
            Size = new Size(340, 250);
            StartPosition = FormStartPosition.CenterParent;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;

            Satir("Salon adı:", 15, txtAd = new TextBox { Width = 180 });
            Satir("Satır sayısı:", 55, nudSatir = new NumericUpDown { Width = 80, Minimum = 1, Maximum = 26, Value = 5 });
            Satir("Sütun sayısı:", 95, nudSutun = new NumericUpDown { Width = 80, Minimum = 1, Maximum = 30, Value = 8 });

            var btnKaydet = new Button { Text = "Kaydet", Location = new Point(80, 150), Size = new Size(90, 32) };
            btnKaydet.Click += BtnKaydet_Click;
            var btnIptal = new Button { Text = "İptal", Location = new Point(180, 150), Size = new Size(90, 32), DialogResult = DialogResult.Cancel };
            Controls.Add(btnKaydet); Controls.Add(btnIptal);

            if (salonId != null)
            {
                var dt = VeriTabani.ExecuteQuery("SELECT * FROM Salonlar WHERE SalonId=@id", VeriTabani.P("@id", salonId));
                if (dt.Rows.Count > 0)
                {
                    txtAd.Text = dt.Rows[0]["Ad"].ToString();
                    nudSatir.Value = Convert.ToInt32(dt.Rows[0]["SatirSayisi"]);
                    nudSutun.Value = Convert.ToInt32(dt.Rows[0]["SutunSayisi"]);
                }
                nudSatir.Enabled = false;   // koltuklar zaten üretildi
                nudSutun.Enabled = false;
            }
        }

        private void Satir(string etiket, int y, Control c)
        {
            Controls.Add(new Label { Text = etiket, Location = new Point(15, y + 4), AutoSize = true });
            c.Location = new Point(110, y);
            Controls.Add(c);
        }

        private void BtnKaydet_Click(object sender, EventArgs e)
        {
            try
            {
                var salon = new Salon(txtAd.Text, (int)nudSatir.Value, (int)nudSutun.Value);   // doğrulama
                if (_salonId == null)
                    VeriTabani.SalonEkle(salon);
                else
                {
                    VeriTabani.ExecuteNonQuery("UPDATE Salonlar SET Ad=@ad WHERE SalonId=@id",
                        VeriTabani.P("@ad", salon.Ad), VeriTabani.P("@id", _salonId));
                    VeriTabani.LogYaz("SalonGuncelle", $"{salon.Ad} (SalonId: {_salonId}) güncellendi.");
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
