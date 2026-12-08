namespace SinemaOtomasyonu.Models
{
    /// <summary>Taban sınıf: en az 2 virtual metot içerir.</summary>
    public class Bilet
    {
        public int Id { get; set; }
        public Seans Seans { get; }
        public Koltuk Koltuk { get; }

        public Bilet(Seans seans, Koltuk koltuk)
        {
            if (seans == null) throw new ArgumentException("Seans boş olamaz.");
            if (koltuk == null) throw new ArgumentException("Koltuk boş olamaz.");

            // Koltuk müsaitlik kontrolü
            if (koltuk.Dolu)
                throw new KoltukDoluException($"{koltuk.No} numaralı koltuk dolu. Lütfen başka bir koltuk seçin.");

            Seans = seans;
            Koltuk = koltuk;
            koltuk.Dolu = true;   // bilet kesildi, koltuk artık dolu
        }

        public virtual string BiletTuru => "Bilet";

        /// <summary>Temel fiyat + (3D/IMAX ise) format ek ücreti * koltuk tipi çarpanı.</summary>
        public virtual decimal FiyatHesapla()
        {
            decimal fiyat = Seans.TemelFiyat;
            if (Seans.Film.Format == "3D" || Seans.Film.Format == "IMAX")
                fiyat += Seans.UcDEkUcret;
            return Math.Round(fiyat * Koltuk.TipCarpani, 2);
        }

        public virtual string BiletBilgisiYaz()
        {
            return $"[{BiletTuru}] {Seans.Film.Ad} ({Seans.Film.Format}) - {Seans.Salon.Ad} - Koltuk {Koltuk.No} ({Koltuk.KoltukTipi})";
        }
    }

    public class TamBilet : Bilet
    {
        public TamBilet(Seans seans, Koltuk koltuk) : base(seans, koltuk) { }

        public override string BiletTuru => "Tam";

        public override decimal FiyatHesapla() => base.FiyatHesapla();   // indirim yok
    }

    public class OgrenciBileti : Bilet
    {
        public OgrenciBileti(Seans seans, Koltuk koltuk) : base(seans, koltuk) { }

        public override string BiletTuru => "Öğrenci";

        // %25 indirim
        public override decimal FiyatHesapla() => Math.Round(base.FiyatHesapla() * 0.75m, 2);
    }

    public class VIPBilet : Bilet
    {
        public VIPBilet(Seans seans, Koltuk koltuk) : base(seans, koltuk) { }

        public override string BiletTuru => "VIP";

        // %50 ek ücret
        public override decimal FiyatHesapla() => Math.Round(base.FiyatHesapla() * 1.5m, 2);

        public override string BiletBilgisiYaz() => base.BiletBilgisiYaz() + " (VIP Ayrıcalıklı)";
    }
}
