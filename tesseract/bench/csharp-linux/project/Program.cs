using System;
using System.IO;
using TesseractOCR;
using TesseractOCR.Enums;

// Quickstart exactly as in the TesseractOCR README: engine -> image -> page -> text.
var tessdata = Path.Combine(AppContext.BaseDirectory, "tessdata");
Console.WriteLine("tessdata: " + string.Join(",", Directory.GetFiles(tessdata)));
foreach (var file in args)
{
    Console.WriteLine("=== " + file);
    try
    {
        using var engine = new Engine(tessdata, Language.English);
        using var img = TesseractOCR.Pix.Image.LoadFromFile(file);
        using var page = engine.Process(img);
        Console.WriteLine("mean_confidence " + page.MeanConfidence);
        Console.WriteLine("--- text");
        Console.Write(page.Text);
        Console.WriteLine("--- end");
    }
    catch (Exception e)
    {
        Console.WriteLine("FAIL " + e.GetType().Name + ": " + e.Message);
        for (var i = e.InnerException; i != null; i = i.InnerException)
            Console.WriteLine("  inner " + i.GetType().Name + ": " + i.Message);
    }
}
