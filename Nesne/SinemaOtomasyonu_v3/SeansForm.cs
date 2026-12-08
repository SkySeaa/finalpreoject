using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.UI;
using System.Drawing;
using System.Windows.Forms;

namespace SinemaOtomasyonu.Forms
{
    public class SeansForm : Form
    {
        private DataGridView dgv;
        private TextBox txtAra;

        public SeansForm()
        {
            Text = "Seans Yönetimi";
            Size = new Size(860, 500);
            StartPosition = FormStartPosition.CenterParent;

            Controls.Add(new Label { Text = "Film ara:", Location = new Point(15, 16), AutoSize = true });
            txtAra = new TextBox { Location = new Point(80, 12), Width = 220 };
            txtAra.TextChanged += (s, e) => Listele();
            Controls.Add(txtAra);

            dgv = new DataGridView
            {
                Location = new Point(15, 45),
                Size = new Size(815, 360),
                ReadOnly = true,
                AllowUserToAddRows = false,
                MultiSelect = false,
                SelectionMode = DataGridViewSelectionMode.FullRowSelect,
                AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill,
                Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right
            };
            Controls.Add(dgv);

            Controls.Add(Dugme("Ekle", 15, (s, e) => { if (new SeansEkleForm(null).ShowDialog() == DialogResult.OK) Listele(); }));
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
                Text = metin, Location = new Point(x, 415), Size = new Size(100, 32),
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
                    @"SELECT se.SeansId, f.Ad AS Film, f.Format, sa.Ad AS Salon, se.Tarih, se.TemelFiyat,
                             ISNULL(ft.EkUcret, 0) AS FormatEkUcreti
                      FROM Seanslar se
                      JOIN Filmler f ON f.FilmId = se.FilmId
                      LEFT JOIN FormatTarifeleri ft ON ft.FormatAd = f.Format
                      JOIN Salonlar sa ON sa.SalonId = se.SalonId
                      WHERE f.Ad LIKE @a
                      ORDER BY se.Tarih",
                    VeriTabani.P("@a", "%" + txtAra.Text.Trim() + "%"));
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanına bağlanılamadı:\n" + ex.Message, "Hata",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private int? SeciliId() =>
            dgv.CurrentRow == null ? (int?)null : Convert.ToInt32(dgv.CurrentRow.Cells["SeansId"].Value);

        private void BtnGuncelle_Click(object s, EventArgs e)
        {
            int? id = SeciliId();
            if (id == null) { MessageBox.Show("Önce bir seans seçin."); return; }
            if (new SeansEkleForm(id).ShowDialog() == DialogResult.OK) Listele();
        }

        private void BtnSil_Click(object s, EventArgs e)
        {
            int? id = SeciliId();
            if (id == null) { MessageBox.Show("Önce bir seans seçin."); return; }
            if (MessageBox.Show("Seçili seans silinsin mi?", "Onay", MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question) != DialogResult.Yes) return;
            try
            {
                VeriTabani.ExecuteNonQuery("DELETE FROM Seanslar WHERE SeansId=@id", VeriTabani.P("@id", id));
                VeriTabani.LogYaz("SeansSil", $"SeansId: {id} silindi.");
                Listele();
            }
            catch (SqlException)
            {
                MessageBox.Show("Bu seans için satılmış biletler var, silinemez.", "Silinemedi",
                    MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }
    }
}
