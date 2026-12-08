namespace SinemaOtomasyonu.Models
{
    /// <summary>Dolu bir koltuk için bilet kesilmek istendiğinde fırlatılır.</summary>
    public class KoltukDoluException : Exception
    {
        public KoltukDoluException(string mesaj) : base(mesaj) { }
    }
}
