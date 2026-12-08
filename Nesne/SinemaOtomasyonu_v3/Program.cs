using SinemaOtomasyonu.Forms;

namespace SinemaOtomasyonu
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            ApplicationConfiguration.Initialize();
            Application.Run(new AnaForm());
        }
    }
}
