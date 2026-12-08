namespace SinemaOtomasyonu.Models
{
    public class Salon
    {
        public int Id { get; set; }
        public string Ad { get; set; }
        public int SatirSayisi { get; set; }
        public int SutunSayisi { get; set; }
        public int Kapasite => SatirSayisi * SutunSayisi;

        // Aşırı yüklenmiş kurucu 1: varsayılan 5x8 salon
        public Salon(string ad) : this(ad, 5, 8) { }

        // Aşırı yüklenmiş kurucu 2
        public Salon(string ad, int satir, int sutun)
        {
            if (string.IsNullOrWhiteSpace(ad))
                throw new ArgumentException("Salon adı boş olamaz.");
            if (satir <= 0 || sutun <= 0)
                throw new ArgumentException("Satır ve sütun sayısı 0'dan büyük olmalıdır.");
            if (satir > 26)
                throw new ArgumentException("Satır sayısı en fazla 26 olabilir (A-Z).");
            if (sutun > 30)
                throw new ArgumentException("Sütun sayısı en fazla 30 olabilir.");
            Ad = ad.Trim();
            SatirSayisi = satir;
            SutunSayisi = sutun;
        }
    }
}
