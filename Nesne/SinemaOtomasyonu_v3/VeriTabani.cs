using System.Data;
using Microsoft.Data.SqlClient;
using SinemaOtomasyonu.Models;

namespace SinemaOtomasyonu.Data
{
    /// <summary>Tüm SQL Server erişimi (11 tabloluk SinemaDB) bu sınıf üzerinden yapılır.</summary>
    public static class VeriTabani
    {
        // Gerekirse sunucu adını kendi SQL Server'ınıza göre değiştirin (örn. localhost\SQLEXPRESS)
        public static string BaglantiDizesi =
                         @"Server=DESKTOP-506LOSE\SQLEXPRESS;Database=SinemaDB;Trusted_Connection=True;TrustServerCertificate=True;";

        public static SqlParameter P(string ad, object deger) =>
            new SqlParameter(ad, deger ?? DBNull.Value);

        public static DataTable ExecuteQuery(string sql, params SqlParameter[] prm)
        {
            using var con = new SqlConnection(BaglantiDizesi);
            using var cmd = new SqlCommand(sql, con);
            if (prm != null && prm.Length > 0) cmd.Parameters.AddRange(prm);
            var dt = new DataTable();
            using var da = new SqlDataAdapter(cmd);
            da.Fill(dt);
            return dt;
        }

        public static int ExecuteNonQuery(string sql, params SqlParameter[] prm)
        {
            using var con = new SqlConnection(BaglantiDizesi);
            using var cmd = new SqlCommand(sql, con);
            if (prm != null && prm.Length > 0) cmd.Parameters.AddRange(prm);
            con.Open();
            return cmd.ExecuteNonQuery();
        }

        public static object ExecuteScalar(string sql, params SqlParameter[] prm)
        {
            using var con = new SqlConnection(BaglantiDizesi);
            using var cmd = new SqlCommand(sql, con);
            if (prm != null && prm.Length > 0) cmd.Parameters.AddRange(prm);
            con.Open();
            return cmd.ExecuteScalar();
        }

        /// <summary>IslemLoglari tablosuna denetim kaydı ekler.</summary>
        public static void LogYaz(string islemTuru, string aciklama)
        {
            ExecuteNonQuery(
                "INSERT INTO IslemLoglari (IslemTuru, Aciklama) VALUES (@tur, @ack)",
                P("@tur", islemTuru), P("@ack", aciklama));
        }

        /// <summary>Salonu ekler, KoltukTipleri ile eşleşen satır x sütun kadar koltuk üretir ve log yazar.</summary>
        public static int SalonEkle(Salon salon)
        {
            using var con = new SqlConnection(BaglantiDizesi);
            con.Open();
            using var tx = con.BeginTransaction();

            try
            {
                using var cmdSalon = new SqlCommand(
                    @"INSERT INTO Salonlar (Ad, SatirSayisi, SutunSayisi) VALUES (@ad, @sat, @sut);
                      SELECT CAST(SCOPE_IDENTITY() AS INT);", con, tx);
                cmdSalon.Parameters.AddRange(new[]
                {
                    P("@ad", salon.Ad),
                    P("@sat", salon.SatirSayisi),
                    P("@sut", salon.SutunSayisi)
                });
                int id = Convert.ToInt32(cmdSalon.ExecuteScalar());

                using var cmdTip = new SqlCommand(
                    @"SELECT TOP 1 KoltukTipiId FROM KoltukTipleri
                      WHERE Ad = CASE WHEN @ad LIKE N'%VIP%' THEN N'VIP' ELSE N'Standart' END;", con, tx);
                cmdTip.Parameters.Add(P("@ad", salon.Ad));
                int koltukTipiId = Convert.ToInt32(cmdTip.ExecuteScalar() ?? 1);

                using var cmdKoltuk = new SqlCommand(
                    @";WITH Sat AS (SELECT TOP (@r) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS n FROM sys.all_objects),
                            Sut AS (SELECT TOP (@c) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS n FROM sys.all_objects)
                      INSERT INTO Koltuklar (SalonId, KoltukTipiId, Satir, Sutun)
                      SELECT @id, @tipId, Sat.n, Sut.n FROM Sat CROSS JOIN Sut;", con, tx);
                cmdKoltuk.Parameters.AddRange(new[]
                {
                    P("@r", salon.SatirSayisi),
                    P("@c", salon.SutunSayisi),
                    P("@id", id),
                    P("@tipId", koltukTipiId)
                });
                cmdKoltuk.ExecuteNonQuery();

                using var cmdLog = new SqlCommand(
                    "INSERT INTO IslemLoglari (IslemTuru, Aciklama) VALUES (N'SalonEkle', @ack)", con, tx);
                cmdLog.Parameters.Add(P("@ack", $"{salon.Ad} ({salon.SatirSayisi}x{salon.SutunSayisi}) tanımlandı."));
                cmdLog.ExecuteNonQuery();

                tx.Commit();
                salon.Id = id;
                return id;
            }
            catch
            {
                tx.Rollback();
                throw;
            }
        }

        /// <summary>Seansı film, salon ve FormatTarifeleri ek ücretiyle birlikte getirir.</summary>
        public static Seans SeansGetir(int seansId)
        {
            var dt = ExecuteQuery(
                @"SELECT se.SeansId, se.Tarih, se.TemelFiyat,
                         f.FilmId, f.Ad AS FilmAd, f.Sure, f.Tur, f.Format, f.YasSiniri,
                         ISNULL(ft.EkUcret, 0) AS FormatEkUcret,
                         sa.SalonId, sa.Ad AS SalonAd, sa.SatirSayisi, sa.SutunSayisi
                  FROM Seanslar se
                  JOIN Filmler f ON f.FilmId = se.FilmId
                  LEFT JOIN FormatTarifeleri ft ON ft.FormatAd = f.Format
                  JOIN Salonlar sa ON sa.SalonId = se.SalonId
                  WHERE se.SeansId = @id", P("@id", seansId));

            if (dt.Rows.Count == 0) return null;
            var r = dt.Rows[0];

            var film = new Film(
                r["FilmAd"].ToString(),
                Convert.ToInt32(r["Sure"]),
                r["Tur"] == DBNull.Value ? "Belirtilmedi" : r["Tur"].ToString(),
                r["Format"].ToString(),
                Convert.ToInt32(r["YasSiniri"]))
            {
                Id = Convert.ToInt32(r["FilmId"])
            };

            var salon = new Salon(
                r["SalonAd"].ToString(),
                Convert.ToInt32(r["SatirSayisi"]),
                Convert.ToInt32(r["SutunSayisi"]))
            {
                Id = Convert.ToInt32(r["SalonId"])
            };

            return new Seans(film, salon, Convert.ToDateTime(r["Tarih"]), Convert.ToDecimal(r["TemelFiyat"]))
            {
                Id = Convert.ToInt32(r["SeansId"]),
                UcDEkUcret = Convert.ToDecimal(r["FormatEkUcret"])
            };
        }

        /// <summary>Salonun koltuk matrisini üretir; KoltukTipleri ve aktif Biletler bilgisini yükler.</summary>
        public static Koltuk[,] KoltukMatrisiGetir(Seans seans)
        {
            var matris = new Koltuk[seans.Salon.SatirSayisi, seans.Salon.SutunSayisi];
            var dt = ExecuteQuery(
                @"SELECT k.KoltukId, k.Satir, k.Sutun,
                         kt.Ad AS KoltukTipi, kt.FiyatCarpan,
                         CASE WHEN b.BiletId IS NULL THEN 0 ELSE 1 END AS Dolu
                  FROM Koltuklar k
                  JOIN KoltukTipleri kt ON kt.KoltukTipiId = k.KoltukTipiId
                  LEFT JOIN Biletler b ON b.KoltukId = k.KoltukId AND b.SeansId = @seans AND b.IptalEdildi = 0
                  WHERE k.SalonId = @salon",
                P("@seans", seans.Id), P("@salon", seans.Salon.Id));

            foreach (DataRow r in dt.Rows)
            {
                int sat = Convert.ToInt32(r["Satir"]);
                int sut = Convert.ToInt32(r["Sutun"]);
                if (sat >= 0 && sat < seans.Salon.SatirSayisi && sut >= 0 && sut < seans.Salon.SutunSayisi)
                {
                    matris[sat, sut] = new Koltuk(
                        sat,
                        sut,
                        Convert.ToInt32(r["Dolu"]) == 1,
                        r["KoltukTipi"].ToString(),
                        Convert.ToDecimal(r["FiyatCarpan"]))
                    {
                        Id = Convert.ToInt32(r["KoltukId"])
                    };
                }
            }
            return matris;
        }

        /// <summary>Kesilen bileti Biletler tablosuna kaydeder ve IslemLoglari tablosuna log düşer.</summary>
        public static int BiletKaydet(Bilet bilet, int? kullaniciId = null)
        {
            if (bilet == null) throw new ArgumentException("Bilet boş olamaz.");

            int biletTuruId = Convert.ToInt32(ExecuteScalar(
                "SELECT TOP 1 BiletTuruId FROM BiletTurleri WHERE Ad = @tur",
                P("@tur", bilet.BiletTuru)) ?? 1);

            decimal tutar = bilet.FiyatHesapla();
            int biletId = Convert.ToInt32(ExecuteScalar(
                @"INSERT INTO Biletler (SeansId, KoltukId, BiletTuruId, KullaniciId, Fiyat)
                  VALUES (@seansId, @koltukId, @turId, @kulId, @fiyat);
                  SELECT CAST(SCOPE_IDENTITY() AS INT);",
                P("@seansId", bilet.Seans.Id),
                P("@koltukId", bilet.Koltuk.Id),
                P("@turId", biletTuruId),
                P("@kulId", kullaniciId),
                P("@fiyat", tutar)));

            bilet.Id = biletId;
            LogYaz("BiletSatis", $"{bilet.BiletBilgisiYaz()} | Tutar: {tutar:C2} (BiletId: {biletId})");
            return biletId;
        }

        public static DataTable BufeUrunleriGetir() =>
            ExecuteQuery("SELECT UrunId, Ad, Kategori, Fiyat, StokAdedi FROM BufeUrunleri ORDER BY Kategori, Ad");

        public static DataTable LoglariGetir() =>
            ExecuteQuery("SELECT TOP 100 LogId, IslemTuru, Aciklama, OlusturmaTarihi FROM IslemLoglari ORDER BY LogId DESC");
    }
}
