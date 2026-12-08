namespace SinemaOtomasyonu.Models
{
    public class Koltuk
    {
        public int Id { get; set; }
        public int Satir { get; }
        public int Sutun { get; }
        public bool Dolu { get; set; }
        public string KoltukTipi { get; set; }
        public decimal TipCarpani { get; set; }

        /// <summary>Örn. A1, B5</summary>
        public string No => $"{(char)('A' + Satir)}{Sutun + 1}";

        public Koltuk(int satir, int sutun, bool dolu = false, string koltukTipi = "Standart", decimal tipCarpani = 1.00m)
        {
            if (satir < 0 || sutun < 0)
                throw new ArgumentException("Satır ve sütun değeri negatif olamaz.");

            Satir = satir;
            Sutun = sutun;
            Dolu = dolu;
            KoltukTipi = string.IsNullOrWhiteSpace(koltukTipi) ? "Standart" : koltukTipi.Trim();
            TipCarpani = tipCarpani > 0 ? tipCarpani : 1.00m;
        }
    }
}
