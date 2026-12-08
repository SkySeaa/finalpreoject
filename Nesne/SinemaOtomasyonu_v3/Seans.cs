namespace SinemaOtomasyonu.Models
{
    public class Seans
    {
        public int Id { get; set; }
        public Film Film { get; set; }
        public Salon Salon { get; set; }
        public DateTime Tarih { get; set; }
        public decimal TemelFiyat { get; set; }
        public decimal UcDEkUcret { get; set; } = 30m;   // FormatTarifeleri tablosundan gelen ek ücret

        public Seans(Film film, Salon salon, DateTime tarih, decimal temelFiyat)
        {
            if (film == null) throw new ArgumentException("Film seçilmelidir.");
            if (salon == null) throw new ArgumentException("Salon seçilmelidir.");
            if (temelFiyat <= 0) throw new ArgumentException("Temel fiyat 0'dan büyük olmalıdır.");
            Film = film;
            Salon = salon;
            Tarih = tarih;
            TemelFiyat = temelFiyat;
        }
    }
}
