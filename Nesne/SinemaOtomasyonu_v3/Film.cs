namespace SinemaOtomasyonu.Models
{
    public class Film
    {
        public int Id { get; set; }
        public string Ad { get; set; }
        public int Sure { get; set; }          // dakika
        public string Tur { get; set; }
        public string Format { get; set; }     // "2D", "3D" veya "IMAX"
        public int YasSiniri { get; set; }

        // Aşırı yüklenmiş kurucu 1
        public Film(string ad, int sure) : this(ad, sure, "Belirtilmedi", "2D", 0) { }

        // Aşırı yüklenmiş kurucu 2 (doğrulamalı)
        public Film(string ad, int sure, string tur, string format, int yasSiniri)
        {
            if (string.IsNullOrWhiteSpace(ad))
                throw new ArgumentException("Film adı boş olamaz.");
            if (sure <= 0)
                throw new ArgumentException("Film süresi 0'dan büyük olmalıdır.");

            string fmt = string.IsNullOrWhiteSpace(format) ? "" : format.Trim().ToUpperInvariant();
            if (fmt != "2D" && fmt != "3D" && fmt != "IMAX")
                throw new ArgumentException("Format 2D, 3D veya IMAX olmalıdır.");
            if (yasSiniri < 0)
                throw new ArgumentException("Yaş sınırı negatif olamaz.");

            Ad = ad.Trim();
            Sure = sure;
            Tur = string.IsNullOrWhiteSpace(tur) ? "Belirtilmedi" : tur.Trim();
            Format = fmt;
            YasSiniri = yasSiniri;
        }
    }
}
