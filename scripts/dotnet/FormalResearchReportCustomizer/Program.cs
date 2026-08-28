using DocumentFormat.OpenXml.Packaging;
using DocumentFormat.OpenXml.Validation;
using DocumentFormat.OpenXml.Wordprocessing;

namespace FormalResearchReportCustomizer;

internal static class Program
{
    private sealed record Profile(
        string PackageTitle,
        string PackageSubject,
        string PackageDescription,
        string PackageCategory,
        string ContentStatus,
        string CoverLine1,
        string CoverLine2,
        string Subtitle,
        string Status,
        string Version,
        string Reader,
        string EvidenceBoundary,
        string Purpose,
        string Note,
        string Date,
        string Header,
        string FooterPrefix);

    private static readonly IReadOnlyDictionary<string, Profile> Profiles =
        new Dictionary<string, Profile>(StringComparer.OrdinalIgnoreCase)
        {
            ["opening"] = new(
                "LifeTwin 跨数据集电池寿命研究开题报告（回顾性重建 R4R1）",
                "研究问题、区间删失终点、来源级验证、竞品差异与20周计划",
                "依据带日期研究记录于2026-08-24回顾性重建；R4R1移除本机绝对路径并保留竞品矩阵、表格化参考文献和A34运行边界；非同期提交、不得倒签。",
                "科研开题报告回顾性重建稿",
                "非同期提交件；A34运行中；当前JCR Q1科学门未通过",
                "LifeTwin 跨数据集电池寿命研究",
                "开题报告（回顾性重建稿）",
                "研究问题、方法、竞品差异、数据门、统计对象与20周计划",
                "真实生成于2026-08-24；R4R1更新于A34运行期间；非同期提交、不得倒签；学校模板待映射",
                "R4R1 · 2026-08-24",
                "本科科研学习者、项目指导者与阶段审阅者",
                "计划、假设、竞品差异与重建时已知结果严格分层；A34中间状态不作科学结果",
                "通用开题结构底稿；获得学校模板后仅作版式映射",
                "本稿不伪装成开题当日记录。回顾性偏差、直接竞品与A34运行边界单列；当前模型就绪来源0、留出0、无V2模型结果。",
                "真实生成日期：2026 年 8 月 24 日",
                "开题报告回顾性重建R4R1｜非同期提交·A34运行中·当前0/0",
                "开题报告回顾性重建稿 · 第 "),
            ["midterm"] = new(
                "LifeTwin 跨数据集电池寿命研究中期报告（回顾性重建 R4R1）",
                "V1阶段工作、负结果、协议偏差、竞品差异与后半程整改路线",
                "依据V1协议、Week 1–13产物和机器结果于2026-08-24回顾性重建；R4R1移除本机绝对路径并保留竞品、表格化参考文献和A34运行边界；非同期提交。",
                "科研中期报告回顾性重建稿",
                "V1结果不支持H1/H2；A34运行中；当前JCR Q1科学门未通过",
                "LifeTwin 跨数据集电池寿命研究",
                "中期报告（回顾性重建稿）",
                "阶段工作、正式负结果、竞品差异、偏差披露与后半程完成判据",
                "真实生成于2026-08-24；R4R1更新于A34运行期间；非同期提交、不得倒签；V1与当前状态分层",
                "R4R1 · 2026-08-24",
                "本科科研学习者、项目指导者与阶段审阅者",
                "V1两来源历史探索与A34运行中0/0科学状态严格分层",
                "中期证据交接底稿；不能替代当前状态或最终投稿稿",
                "H1不可估、H2不支持、区间欠覆盖均原样保留。A34中间进度不是结果；当前无V2模型/强基线/留出结果。",
                "真实生成日期：2026 年 8 月 24 日",
                "中期报告回顾性重建R4R1｜V1历史探索·A34运行中·当前0/0",
                "中期报告回顾性重建稿 · 第 ")
        };

    private static readonly IReadOnlyDictionary<string, Func<Profile, string>>
        StageReplacements = new Dictionary<string, Func<Profile, string>>
        {
            ["LifeTwin 早期循环寿命论文"] = profile => profile.CoverLine1,
            ["20 周科研项目阶段学习报告"] = profile => profile.CoverLine2,
            ["从电池基础、无泄漏数据工程到跨数据集选择性预测的入门教程"] = profile => profile.Subtitle,
            ["当前进度：第 1–13 周正式实验完成；第 14–15 周旧配置停在 Tongji 输入门前；第 16 周 development 图组已完成"] = profile => profile.Status,
            ["V1.3 · 2026-08-23"] = profile => profile.Version,
            ["第一次接触电池寿命预测、机器学习和科研实验的本科生"] = profile => profile.Reader,
            ["只采用仓库冻结记录和机器结果；探索性、推断性与待确认结论明确分开"] = profile => profile.EvidenceBoundary,
            ["阶段进度报告 + 方法教材 + 后续第14–20周执行地图"] = profile => profile.Purpose,
            ["阅读目标：读完后，你应能用自己的话解释论文在解决什么问题、数据如何防泄漏、模型怎样训练、风险与区间怎样评价，以及当前证据能够和不能够支持什么。"] = profile => profile.Note,
            ["阶段冻结日期：2026 年 8 月 23 日"] = profile => profile.Date,
            ["LifeTwin 20 周科研项目阶段学习报告"] = profile => profile.Header,
            ["阶段学习报告 · 第 "] = profile => profile.FooterPrefix
        };

    public static int Main(string[] args)
    {
        if (args.Length != 3 || !Profiles.TryGetValue(args[0], out Profile? profile))
        {
            Console.Error.WriteLine(
                "Usage: FormalResearchReportCustomizer <opening|midterm> <base.docx> <output.docx>");
            return 2;
        }

        string source = Path.GetFullPath(args[1]);
        string output = Path.GetFullPath(args[2]);
        if (!File.Exists(source))
        {
            Console.Error.WriteLine($"Base DOCX does not exist: {source}");
            return 3;
        }
        if (File.Exists(output))
        {
            Console.Error.WriteLine($"Refusing to overwrite: {output}");
            return 4;
        }

        Directory.CreateDirectory(Path.GetDirectoryName(output)!);
        File.Copy(source, output, overwrite: false);
        using (WordprocessingDocument document = WordprocessingDocument.Open(output, true))
        {
            ReplaceText(document, profile);
            MainDocumentPart mainPart = document.MainDocumentPart
                ?? throw new InvalidOperationException("DOCX has no main document part.");
            Document documentRoot = mainPart.Document
                ?? throw new InvalidOperationException("DOCX has no document root.");
            document.PackageProperties.Title = profile.PackageTitle;
            document.PackageProperties.Subject = profile.PackageSubject;
            document.PackageProperties.Description = profile.PackageDescription;
            document.PackageProperties.Category = profile.PackageCategory;
            document.PackageProperties.ContentStatus = profile.ContentStatus;
            document.PackageProperties.Created = new DateTime(
                2026, 8, 24, 0, 0, 0, DateTimeKind.Local);
            document.PackageProperties.Modified = new DateTime(
                2026, 8, 24, 0, 0, 0, DateTimeKind.Local);
            documentRoot.Save();
            foreach (HeaderPart header in mainPart.HeaderParts)
            {
                header.Header?.Save();
            }
            foreach (FooterPart footer in mainPart.FooterParts)
            {
                footer.Footer?.Save();
            }
        }

        using WordprocessingDocument validationDocument =
            WordprocessingDocument.Open(output, false);
        List<ValidationErrorInfo> errors = new OpenXmlValidator(
            DocumentFormat.OpenXml.FileFormatVersions.Office2013)
            .Validate(validationDocument)
            .ToList();
        Console.WriteLine($"Created: {output}");
        Console.WriteLine($"Bytes: {new FileInfo(output).Length}");
        Console.WriteLine($"OpenXML validation errors: {errors.Count}");
        return errors.Count == 0 ? 0 : 1;
    }

    private static void ReplaceText(
        WordprocessingDocument document,
        Profile profile)
    {
        MainDocumentPart mainPart = document.MainDocumentPart
            ?? throw new InvalidOperationException("DOCX has no main document part.");
        Document documentRoot = mainPart.Document
            ?? throw new InvalidOperationException("DOCX has no document root.");
        IEnumerable<Text> texts = documentRoot.Descendants<Text>();
        texts = texts
            .Concat(mainPart.HeaderParts.SelectMany(
                part => part.Header?.Descendants<Text>() ?? Enumerable.Empty<Text>()))
            .Concat(mainPart.FooterParts.SelectMany(
                part => part.Footer?.Descendants<Text>() ?? Enumerable.Empty<Text>()));

        int replaced = 0;
        foreach (Text text in texts)
        {
            if (StageReplacements.TryGetValue(text.Text, out Func<Profile, string>? replacement))
            {
                text.Text = replacement(profile);
                replaced++;
            }

            // R4R1 is a packaging-only forward revision of the R4 Markdown
            // content. Update the visible source heading/status in the DOCX
            // without rewriting the immutable R4 Markdown snapshot.
            text.Text = text.Text
                .Replace("回顾性重建 R4", "回顾性重建 R4R1", StringComparison.Ordinal)
                .Replace("R4 更新于 A34", "R4R1 更新于 A34", StringComparison.Ordinal);
        }
        if (replaced != StageReplacements.Count)
        {
            throw new InvalidOperationException(
                $"Expected {StageReplacements.Count} exact profile replacements, observed {replaced}.");
        }
    }
}
