using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Data;
using SinemaOtomasyonu.Models;
using SinemaOtomasyonu.UI;
using System.Drawing;
using System.Windows.Forms;

namespace SinemaOtomasyonu.Forms
{
    /// <summary>
    /// Seans seçilir, salon planı buton matrisi olarak çizilir (dolu koltuklar kırmızı).
    /// Bilet türüne göre çok şekilli fiyat hesaplanır ve veritabanına kaydedilebilir.
    /// </summary>
    public class KoltukSecimForm : Form
    {
        private Seans _seans;
        private Koltuk[,] _koltuklar;
        private readonly List<Bilet> _biletler = new List<Bilet>();   // çok şekilli liste
        private bool _yukleniyor;

        private ComboBox cmbSeans, cmbTur, cmbPersonel;
        private Label lblFiyat, lblToplam;
        private Panel pnlSalon;
        private ListBox lstBiletler;

        public KoltukSecimForm()
        {
            ArayuzuOlustur();
            PersonelleriYukle();
            SeanslariYukle();
            // Örnek: FilmForm() kurucusunun en sonu
            Tema.FormuSusle(this, "Film Yönetimi");
        }

        private void ArayuzuOlustur()
        {
            Text = "Bilet Satışı ve Koltuk Seçimi";
            Size = new Size(940, 620);
            StartPosition = FormStartPosition.CenterParent;

            Controls.Add(new Label { Text = "Seans:", Location = new Point(15, 18), AutoSize = true });
            cmbSeans = new ComboBox { Location = new Point(65, 14), Width = 320, DropDownStyle = ComboBoxStyle.DropDownList };
            cmbSeans.SelectedIndexChanged += (s, e) => { if (!_yukleniyor) SeansYukle(); };
            Controls.Add(cmbSeans);

            Controls.Add(new Label { Text = "Bilet türü:", Location = new Point(400, 18), AutoSize = true });
            cmbTur = new ComboBox { Location = new Point(468, 14), Width = 100, DropDownStyle = ComboBoxStyle.DropDownList };
            cmbTur.Items.AddRange(new object[] { "Tam", "Öğrenci", "VIP" });
            cmbTur.SelectedIndex = 0;
            cmbTur.SelectedIndexChanged += (s, e) => FiyatOnizlemeGuncelle();
            Controls.Add(cmbTur);

            Controls.Add(new Label { Text = "Gişe:", Location = new Point(580, 18), AutoSize = true });
            cmbPersonel = new ComboBox { Location = new Point(620, 14), Width = 140, DropDownStyle = ComboBoxStyle.DropDownList };
            Controls.Add(cmbPersonel);

            lblFiyat = new Label { Location = new Point(772, 18), AutoSize = true, Font = new Font("Segoe UI", 9.5f, FontStyle.Bold) };
            Controls.Add(lblFiyat);

            Controls.Add(new Label
            {
                Text = "PERDE", Location = new Point(15, 55), Size = new Size(600, 24),
                TextAlign = ContentAlignment.MiddleCenter, BackColor = Color.DimGray, ForeColor = Color.White
            });

            pnlSalon = new Panel
            {
                Location = new Point(15, 85), Size = new Size(600, 420),
                AutoScroll = true, BorderStyle = BorderStyle.FixedSingle
            };
            Controls.Add(pnlSalon);

            lstBiletler = new ListBox { Location = new Point(635, 55), Size = new Size(275, 320), HorizontalScrollbar = true };
            Controls.Add(lstBiletler);

            lblToplam = new Label { Location = new Point(635, 385), AutoSize = true, Font = new Font("Segoe UI", 10, FontStyle.Bold) };
            Controls.Add(lblToplam);

            var btnFiyatlar = new Button { Text = "Fiyatları Listele (Çok Şekillilik)", Location = new Point(635, 420), Size = new Size(275, 34) };
            btnFiyatlar.Click += BtnFiyatlar_Click;
            Controls.Add(btnFiyatlar);

            var btnSatisKaydet = new Button
            {
                Text = "Biletleri Veritabanına Kaydet",
                Location = new Point(635, 462),
                Size = new Size(275, 38),
                BackColor = Color.SeaGreen,
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat
            };
            btnSatisKaydet.Click += BtnSatisKaydet_Click;
            Controls.Add(btnSatisKaydet);

            Controls.Add(new Label
            {
                Text = "Yeşil: Boş (Standart)    Altın: Boş (VIP Koltuk)    Kırmızı: Dolu",
                Location = new Point(15, 515),
                AutoSize = true
            });
        }

        private void PersonelleriYukle()
        {
            try
            {
                cmbPersonel.DisplayMember = "AdSoyad";
                cmbPersonel.ValueMember = "KullaniciId";
                cmbPersonel.DataSource = VeriTabani.ExecuteQuery(
                    "SELECT KullaniciId, AdSoyad FROM Kullanicilar WHERE Aktif = 1 ORDER BY KullaniciId");
            }
            catch
            {
                // Kullanıcı tablosu boşsa veya bağlantı yoksa sessiz geç
            }
        }

        private void SeanslariYukle()
        {
            try
            {
                _yukleniyor = true;
                cmbSeans.DisplayMember = "Aciklama";
                cmbSeans.ValueMember = "SeansId";
                cmbSeans.DataSource = VeriTabani.ExecuteQuery(
                    @"SELECT se.SeansId,
                             CONCAT(f.Ad, ' (', f.Format, ') | ', sa.Ad, ' | ', FORMAT(se.Tarih, 'dd.MM HH:mm')) AS Aciklama
                      FROM Seanslar se
                      JOIN Filmler f ON f.FilmId = se.FilmId
                      JOIN Salonlar sa ON sa.SalonId = se.SalonId
                      ORDER BY se.Tarih");
                _yukleniyor = false;

                if (cmbSeans.Items.Count > 0) SeansYukle();
                else MessageBox.Show("Henüz seans tanımlı değil.", "Bilgi");
            }
            catch (SqlException ex)
            {
                _yukleniyor = false;
                MessageBox.Show("Veritabanına bağlanılamadı:\n" + ex.Message, "Hata",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void SeansYukle()
        {
            if (cmbSeans.SelectedValue == null) return;
            int id = Convert.ToInt32(cmbSeans.SelectedValue);

            _seans = VeriTabani.SeansGetir(id);
            if (_seans == null) return;
            _koltuklar = VeriTabani.KoltukMatrisiGetir(_seans);

            _biletler.Clear();
            lstBiletler.Items.Clear();
            ToplamGuncelle();
            SalonuCiz();
            FiyatOnizlemeGuncelle();
        }

        private void SalonuCiz()
        {
            pnlSalon.Controls.Clear();
            const int boyut = 42, bosluk = 6;

            for (int i = 0; i < _seans.Salon.SatirSayisi; i++)
            {
                for (int j = 0; j < _seans.Salon.SutunSayisi; j++)
                {
                    Koltuk k = _koltuklar[i, j];
                    if (k == null) continue;
                    var btn = new Button
                    {
                        Text = k.No, Tag = k,
                        Size = new Size(boyut, boyut),
                        Location = new Point(10 + j * (boyut + bosluk), 10 + i * (boyut + bosluk)),
                        FlatStyle = FlatStyle.Flat,
                        Font = new Font("Segoe UI", 8)
                    };
                    KoltukRenginiAyarla(btn, k);
                    btn.Click += KoltukButon_Click;
                    pnlSalon.Controls.Add(btn);
                }
            }
        }

        private static void KoltukRenginiAyarla(Button btn, Koltuk k)
        {
            if (k.Dolu)
            {
                btn.BackColor = Color.Red;
                btn.ForeColor = Color.White;
                btn.Enabled = false;
            }
            else if (string.Equals(k.KoltukTipi, "VIP", StringComparison.OrdinalIgnoreCase))
            {
                btn.BackColor = Color.Gold;
                btn.ForeColor = Color.Black;
                btn.Enabled = true;
            }
            else
            {
                btn.BackColor = Color.LightGreen;
                btn.ForeColor = Color.Black;
                btn.Enabled = true;
            }
        }

        // Seçilen türe göre bilet nesnesi üretir (taban sınıf referansı, türetilmiş nesne)
        private Bilet BiletOlustur(Koltuk koltuk)
        {
            switch (cmbTur.SelectedItem.ToString())
            {
                case "Öğrenci": return new OgrenciBileti(_seans, koltuk);
                case "VIP":     return new VIPBilet(_seans, koltuk);
                default:        return new TamBilet(_seans, koltuk);
            }
        }

        // Yan etkisiz önizleme: sahte koltukla fiyat hesaplanır
        private void FiyatOnizlemeGuncelle()
        {
            if (_seans == null) { lblFiyat.Text = ""; return; }
            Bilet onizleme = BiletOlustur(new Koltuk(0, 0));
            lblFiyat.Text = $"{onizleme.FiyatHesapla():C2}";
        }

        private void KoltukButon_Click(object sender, EventArgs e)
        {
            var btn = (Button)sender;
            var koltuk = (Koltuk)btn.Tag;

            try
            {
                Bilet bilet = BiletOlustur(koltuk);
                _biletler.Add(bilet);
                KoltukRenginiAyarla(btn, koltuk);
                lstBiletler.Items.Add($"{bilet.BiletBilgisiYaz()} - {bilet.FiyatHesapla():C2}");
                ToplamGuncelle();
            }
            catch (KoltukDoluException ex)
            {
                MessageBox.Show(ex.Message, "Koltuk Dolu", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                KoltukRenginiAyarla(btn, koltuk);
            }
            catch (ArgumentException ex)
            {
                MessageBox.Show(ex.Message, "Geçersiz Veri", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void BtnFiyatlar_Click(object sender, EventArgs e)
        {
            if (_biletler.Count == 0)
            {
                MessageBox.Show("Henüz bilet kesilmedi.", "Bilgi");
                return;
            }

            // Çok şekillilik: her nesne kendi FiyatHesapla() metodunu çalıştırır
            var sb = new System.Text.StringBuilder();
            foreach (Bilet b in _biletler)
                sb.AppendLine($"{b.BiletTuru,-8} | {b.Koltuk.No,-4} | {b.FiyatHesapla():C2}");

            MessageBox.Show(sb.ToString(), "Bilet Fiyatları");
        }

        private void BtnSatisKaydet_Click(object sender, EventArgs e)
        {
            var kaydedilmemis = _biletler.Where(b => b.Id == 0).ToList();
            if (kaydedilmemis.Count == 0)
            {
                MessageBox.Show("Kaydedilecek yeni bilet seçilmedi.", "Bilgi");
                return;
            }

            int? kullaniciId = cmbPersonel.SelectedValue == null ? null : Convert.ToInt32(cmbPersonel.SelectedValue);

            try
            {
                foreach (Bilet b in kaydedilmemis)
                    VeriTabani.BiletKaydet(b, kullaniciId);

                MessageBox.Show($"{kaydedilmemis.Count} adet bilet veritabanına kaydedildi.", "Satış Tamamlandı",
                    MessageBoxButtons.OK, MessageBoxIcon.Information);
                SeansYukle();
            }
            catch (SqlException ex)
            {
                MessageBox.Show("Bilet kaydı sırasında veritabanı hatası:\n" + ex.Message, "Hata",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void ToplamGuncelle()
        {
            decimal toplam = 0;
            foreach (Bilet b in _biletler) toplam += b.FiyatHesapla();
            lblToplam.Text = $"Toplam: {toplam:C2}";
        }
    }
}
