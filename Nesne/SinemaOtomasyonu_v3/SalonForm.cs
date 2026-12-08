using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.UI;
using System.Drawing;
using System.Windows.Forms;

namespace SinemaOtomasyonu.Forms
{
    public class SalonForm : Form
    {
        private DataGridView dgv;

        public SalonForm()
        {
            Text = "Salon Yönetimi";
            Size = new Size(700, 460);
            StartPosition = FormStartPosition.CenterParent;

            dgv = new DataGridView
            {
                Location = new Point(15, 15),
                Size = new Size(655, 340),
                ReadOnly = true,
                AllowUserToAddRows = false,
                MultiSelect = false,
                SelectionMode = DataGridViewSelectionMode.FullRowSelect,
                AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill,
                Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right
            };
            Controls.Add(dgv);

            Controls.Add(Dugme("Ekle", 15, (s, e) => { if (new SalonEkleForm(null).ShowDialog() == DialogResult.OK) Listele(); }));
            Controls.Add(Dugme("Güncelle", 125, BtnGuncelle_Click));
            Controls.Add(Dugme("Sil", 235, BtnSil_Click));
            Listele();

            // Örnek: FilmForm() kurucusunun en sonu
            Tema.FormuSusle(this, "Film Yönetimi");
        }

        private Button Dugme(string metin, int x, EventHandler h)
        {
            var b = new Button
            {
                Text = metin, Location = new Point(x, 370), Size = new Size(100, 32),
                Anchor = AnchorStyles.Bottom | AnchorStyles.Left
            };
            b.Click += h;
            return b;
        }

        private void Listele()
        {
            try
            {
                dgv.DataSource = VeriTabani.ExecuteQuery(
                    @"SELECT s.SalonId, s.Ad, s.SatirSayisi, s.SutunSayisi,
                             s.SatirSayisi * s.SutunSayisi AS Kapasite,
                             ISNULL(MAX(kt.Ad), N'Standart') AS KoltukTipi
                      FROM Salonlar s
                      LEFT JOIN Koltuklar k ON k.SalonId = s.SalonId
                      LEFT JOIN KoltukTipleri kt ON kt.KoltukTipiId = k.KoltukTipiId
                      GROUP BY s.SalonId, s.Ad, s.SatirSayisi, s.SutunSayisi
                      ORDER BY s.Ad");
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanına bağlanılamadı:\n" + ex.Message, "Hata",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private int? SeciliId() =>
            dgv.CurrentRow == null ? (int?)null : Convert.ToInt32(dgv.CurrentRow.Cells["SalonId"].Value);

        private void BtnGuncelle_Click(object s, EventArgs e)
        {
            int? id = SeciliId();
            if (id == null) { MessageBox.Show("Önce bir salon seçin."); return; }
            if (new SalonEkleForm(id).ShowDialog() == DialogResult.OK) Listele();
        }

        private void BtnSil_Click(object s, EventArgs e)
        {
            int? id = SeciliId();
            if (id == null) { MessageBox.Show("Önce bir salon seçin."); return; }
            string salonAd = dgv.CurrentRow.Cells["Ad"].Value?.ToString() ?? "";
            if (MessageBox.Show("Salon ve koltukları silinsin mi?", "Onay", MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question) != DialogResult.Yes) return;
            try
            {
                VeriTabani.ExecuteNonQuery(
                    "DELETE FROM Koltuklar WHERE SalonId=@id; DELETE FROM Salonlar WHERE SalonId=@id;",
                    VeriTabani.P("@id", id));
                VeriTabani.LogYaz("SalonSil", $"{salonAd} (SalonId: {id}) silindi.");
                Listele();
            }
            catch (SqlException)
            {
                MessageBox.Show("Bu salona ait seans veya bilet kayıtları var, silinemez.", "Silinemedi",
                    MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }
    }
}
