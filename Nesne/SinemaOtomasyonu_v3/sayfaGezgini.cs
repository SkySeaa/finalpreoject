using System;
using System.Collections.Generic;
using System.Windows.Forms;
using SinemaOtomasyonu.Forms;

namespace SinemaOtomasyonu.UI
{
    public enum SayfaTuru
    {
        AnaSayfa,
        Filmler,
        Salonlar,
        Seanslar,
        BiletSatis
    }

    public static class SayfaGezgini
    {
        private static readonly Stack<SayfaTuru> _geriYigini = new();
        private static readonly Stack<SayfaTuru> _ileriYigini = new();
        private static SayfaTuru _aktifSayfa = SayfaTuru.AnaSayfa;
        private static bool _programatikKapatma;

        public static bool GeriGidebilirMi => _geriYigini.Count > 0;
        public static bool IleriGidebilirMi => _ileriYigini.Count > 0;

        public static void Git(Form mevcutForm, SayfaTuru hedef)
        {
            if (hedef == _aktifSayfa) return;

            _geriYigini.Push(_aktifSayfa);
            _ileriYigini.Clear();
            SayfayaGec(mevcutForm, hedef);
        }

        public static void GeriGit(Form mevcutForm)
        {
            if (!GeriGidebilirMi) return;

            _ileriYigini.Push(_aktifSayfa);
            SayfaTuru onceki = _geriYigini.Pop();
            SayfayaGec(mevcutForm, onceki);
        }

        public static void IleriGit(Form mevcutForm)
        {
            if (!IleriGidebilirMi) return;

            _geriYigini.Push(_aktifSayfa);
            SayfaTuru sonraki = _ileriYigini.Pop();
            SayfayaGec(mevcutForm, sonraki);
        }

        public static void AnaSayfayaDon(Form mevcutForm)
        {
            if (_aktifSayfa == SayfaTuru.AnaSayfa) return;

            _geriYigini.Push(_aktifSayfa);
            _ileriYigini.Clear();
            SayfayaGec(mevcutForm, SayfaTuru.AnaSayfa);
        }

        private static void SayfayaGec(Form mevcutForm, SayfaTuru hedef)
        {
            _aktifSayfa = hedef;

            if (hedef == SayfaTuru.AnaSayfa)
            {
                var anaForm = BulAnaForm();
                if (anaForm != null)
                {
                    Tema.YenidenUygula(anaForm);
                    anaForm.Show();
                    anaForm.BringToFront();
                }

                if (mevcutForm != null && mevcutForm is not AnaForm)
                {
                    _programatikKapatma = true;
                    mevcutForm.Close();
                    _programatikKapatma = false;
                }
                return;
            }

            Form yeniForm = SayfaOlustur(hedef);
            if (yeniForm == null) return;

            yeniForm.FormClosed += (s, e) =>
            {
                if (_programatikKapatma) return;
                // Kullanıcı pencereyi sağ üst X tuşuyla kapatırsa Ana Sayfa'ya dön
                if (_aktifSayfa == hedef)
                {
                    _aktifSayfa = SayfaTuru.AnaSayfa;
                    var ana = BulAnaForm();
                    if (ana != null)
                    {
                        Tema.YenidenUygula(ana);
                        ana.Show();
                    }
                }
            };

            yeniForm.Show();
            yeniForm.BringToFront();

            if (mevcutForm != null && mevcutForm is not AnaForm)
            {
                _programatikKapatma = true;
                mevcutForm.Close();
                _programatikKapatma = false;
            }
            else if (mevcutForm is AnaForm)
            {
                mevcutForm.Hide();
            }
        }

        private static Form SayfaOlustur(SayfaTuru sayfa) => sayfa switch
        {
            SayfaTuru.Filmler => new FilmForm(),
            SayfaTuru.Salonlar => new SalonForm(),
            SayfaTuru.Seanslar => new SeansForm(),
            SayfaTuru.BiletSatis => new KoltukSecimForm(),
            _ => null
        };

        private static AnaForm BulAnaForm()
        {
            foreach (Form f in Application.OpenForms)
            {
                if (f is AnaForm ana && !ana.IsDisposed)
                    return ana;
            }
            return null;
        }
    }
}