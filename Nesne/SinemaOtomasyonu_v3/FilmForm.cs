using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.UI;
using System.Drawing;
using System.Windows.Forms;

namespace SinemaOtomasyonu.Forms
{
    /// <summary>Film listesi (DataGridView) + arama. Ekle/Güncelle ayrı formda yapılır.</summary>
    public class FilmForm : Form
    {
        private DataGridView dgv;
        private TextBox txtAra;

        public FilmForm()
        {
            Text = "Film Yönetimi";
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

            Controls.Add(Dugme("Ekle", 15, BtnEkle_Click));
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
                    @"SELECT f.FilmId, f.Ad, f.Sure, f.Tur, f.Format,
                             ISNULL(ft.EkUcret, 0) AS FormatEkUcreti, f.YasSiniri
                      FROM Filmler f
                      LEFT JOIN FormatTarifeleri ft ON ft.FormatAd = f.Format
                      WHERE f.Ad LIKE @a
                      ORDER BY f.Ad",
                    VeriTabani.P("@a", "%" + txtAra.Text.Trim() + "%"));
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanına bağlanılamadı:\n" + ex.Message, "Hata",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private int? SeciliId() =>
            dgv.CurrentRow == null ? (int?)null : Convert.ToInt32(dgv.CurrentRow.Cells["FilmId"].Value);

        private void BtnEkle_Click(object s, EventArgs e)
        {
            if (new FilmEkleForm(null).ShowDialog() == DialogResult.OK) Listele();
        }

        private void BtnGuncelle_Click(object s, EventArgs e)
        {
            int? id = SeciliId();
            if (id == null) { MessageBox.Show("Önce bir film seçin."); return; }
            if (new FilmEkleForm(id).ShowDialog() == DialogResult.OK) Listele();
        }

        private void BtnSil_Click(object s, EventArgs e)
        {
            int? id = SeciliId();
            if (id == null) { MessageBox.Show("Önce bir film seçin."); return; }
            string filmAd = dgv.CurrentRow.Cells["Ad"].Value?.ToString() ?? "";
            if (MessageBox.Show("Seçili film silinsin mi?", "Onay", MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question) != DialogResult.Yes) return;
            try
            {
                VeriTabani.ExecuteNonQuery("DELETE FROM Filmler WHERE FilmId=@id", VeriTabani.P("@id", id));
                VeriTabani.LogYaz("FilmSil", $"{filmAd} (FilmId: {id}) silindi.");
                Listele();
            }
            catch (SqlException)
            {
                MessageBox.Show("Bu filme ait seanslar var, önce seansları silmelisiniz.", "Silinemedi",
                    MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }

    }
}
