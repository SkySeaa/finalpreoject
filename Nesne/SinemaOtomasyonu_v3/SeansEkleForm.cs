using System.Drawing;
using System.Windows.Forms;
using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;

namespace SinemaOtomasyonu.Forms
{
    public class SeansEkleForm : Form
    {
        private readonly int? _seansId;
        private ComboBox cmbFilm, cmbSalon;
        private DateTimePicker dtp;
        private NumericUpDown nudFiyat;

        public SeansEkleForm(int? seansId)
        {
            _seansId = seansId;
            Text = seansId == null ? "Yeni Seans" : "Seans Güncelle";
            Size = new Size(400, 300);
            StartPosition = FormStartPosition.CenterParent;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;

            Satir("Film:", 15, cmbFilm = new ComboBox { Width = 230, DropDownStyle = ComboBoxStyle.DropDownList });
            Satir("Salon:", 55, cmbSalon = new ComboBox { Width = 230, DropDownStyle = ComboBoxStyle.DropDownList });
            Satir("Tarih/saat:", 95, dtp = new DateTimePicker
            {
                Width = 180, Format = DateTimePickerFormat.Custom, CustomFormat = "dd.MM.yyyy HH:mm",
                Value = DateTime.Today.AddHours(20)
            });
            Satir("Temel fiyat:", 135, nudFiyat = new NumericUpDown
            {
                Width = 100, DecimalPlaces = 2, Minimum = 0, Maximum = 5000, Value = 150
            });

            var btnKaydet = new Button { Text = "Kaydet", Location = new Point(100, 190), Size = new Size(90, 32) };
            btnKaydet.Click += BtnKaydet_Click;
            var btnIptal = new Button { Text = "İptal", Location = new Point(200, 190), Size = new Size(90, 32), DialogResult = DialogResult.Cancel };
            Controls.Add(btnKaydet); Controls.Add(btnIptal);

            try
            {
                cmbFilm.DisplayMember = "Ad"; cmbFilm.ValueMember = "FilmId";
                cmbFilm.DataSource = VeriTabani.ExecuteQuery("SELECT FilmId, Ad FROM Filmler ORDER BY Ad");
                cmbSalon.DisplayMember = "Ad"; cmbSalon.ValueMember = "SalonId";
                cmbSalon.DataSource = VeriTabani.ExecuteQuery("SELECT SalonId, Ad FROM Salonlar ORDER BY Ad");

                if (seansId != null)
                {
                    var dt = VeriTabani.ExecuteQuery("SELECT * FROM Seanslar WHERE SeansId=@id", VeriTabani.P("@id", seansId));
                    if (dt.Rows.Count > 0)
                    {
                        var r = dt.Rows[0];
                        cmbFilm.SelectedValue = Convert.ToInt32(r["FilmId"]);
                        cmbSalon.SelectedValue = Convert.ToInt32(r["SalonId"]);
                        dtp.Value = Convert.ToDateTime(r["Tarih"]);
                        nudFiyat.Value = Convert.ToDecimal(r["TemelFiyat"]);
                    }
                }
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanına bağlanılamadı:\n" + ex.Message, "Hata",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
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
            if (cmbFilm.SelectedValue == null || cmbSalon.SelectedValue == null)
            {
                MessageBox.Show("Film ve salon seçmelisiniz.", "Eksik Bilgi", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            if (nudFiyat.Value <= 0)
            {
                MessageBox.Show("Temel fiyat 0'dan büyük olmalıdır.", "Geçersiz Veri", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            try
            {
                var prm = new[]
                {
                    VeriTabani.P("@film", cmbFilm.SelectedValue),
                    VeriTabani.P("@salon", cmbSalon.SelectedValue),
                    VeriTabani.P("@tarih", dtp.Value),
                    VeriTabani.P("@fiyat", nudFiyat.Value)
                };

                if (_seansId == null)
                {
                    VeriTabani.ExecuteNonQuery(
                        "INSERT INTO Seanslar (FilmId, SalonId, Tarih, TemelFiyat) VALUES (@film,@salon,@tarih,@fiyat)", prm);
                    VeriTabani.LogYaz("SeansEkle", $"{cmbFilm.Text} - {cmbSalon.Text} ({dtp.Value:dd.MM.yyyy HH:mm}) eklendi.");
                }
                else
                {
                    var prm2 = new List<SqlParameter>(prm) { VeriTabani.P("@id", _seansId) };
                    VeriTabani.ExecuteNonQuery(
                        "UPDATE Seanslar SET FilmId=@film, SalonId=@salon, Tarih=@tarih, TemelFiyat=@fiyat WHERE SeansId=@id",
                        prm2.ToArray());
                    VeriTabani.LogYaz("SeansGuncelle", $"SeansId: {_seansId} güncellendi.");
                }
                DialogResult = DialogResult.OK;
                Close();
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Veritabanı hatası:\n" + ex.Message, "Hata", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}
