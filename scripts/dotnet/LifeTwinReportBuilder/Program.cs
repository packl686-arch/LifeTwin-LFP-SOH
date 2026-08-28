using System.Buffers.Binary;
using System.Text;
using System.Text.RegularExpressions;
using DocumentFormat.OpenXml;
using DocumentFormat.OpenXml.Packaging;
using DocumentFormat.OpenXml.Validation;
using DocumentFormat.OpenXml.Wordprocessing;
using A = DocumentFormat.OpenXml.Drawing;
using DW = DocumentFormat.OpenXml.Drawing.Wordprocessing;
using PIC = DocumentFormat.OpenXml.Drawing.Pictures;
using WpColor = DocumentFormat.OpenXml.Wordprocessing.Color;
using WpDrawing = DocumentFormat.OpenXml.Wordprocessing.Drawing;
using WpPageSize = DocumentFormat.OpenXml.Wordprocessing.PageSize;
using WpText = DocumentFormat.OpenXml.Wordprocessing.Text;

namespace LifeTwinReportBuilder;

internal static partial class Program
{
    private const int A4WidthDxa = 11906;
    private const int A4HeightDxa = 16838;
    private const int PageTopDxa = 1417;      // 2.5 cm
    private const int PageBottomDxa = 1417;   // 2.5 cm
    private const int PageLeftDxa = 1531;     // 2.7 cm
    private const int PageRightDxa = 1417;    // 2.5 cm
    private const int ContentWidthDxa = A4WidthDxa - PageLeftDxa - PageRightDxa;

    private const string Navy = "17365D";
    private const string Blue = "2F5597";
    private const string MidBlue = "4472C4";
    private const string LightBlue = "D9EAF7";
    private const string VeryLightBlue = "EDF4FA";
    private const string Gray = "666666";
    private const string LightGray = "F2F2F2";
    private const string BorderGray = "A6A6A6";
    private const string BodyEastAsiaFont = "宋体";
    private const string HeadingEastAsiaFont = "黑体";
    private const string LatinFont = "Times New Roman";

    private static NumberingDefinitionsPart? _numberingPart;
    private static int _nextNumberingId = 2;
    private static uint _nextImageId = 1;

    private sealed record ReportProfile(
        string PackageTitle,
        string PackageSubject,
        string PackageDescription,
        string PackageCategory,
        string ContentStatus,
        string CoverTitleLine1,
        string CoverTitleLine2,
        string CoverSubtitle,
        string CoverStatus,
        string Version,
        string Reader,
        string EvidenceBoundary,
        string Purpose,
        string CoverNote,
        string CoverDate,
        string HeaderText,
        string FooterPrefix);

    private static readonly ReportProfile StageProfile = new(
        "LifeTwin 早期循环寿命论文：20 周科研项目阶段学习报告",
        "LifeTwin 早期循环寿命研究的进度、原理、方法、证据与学习指南",
        "依据冻结机器结果编制的第1至13周阶段学习报告，并列出第14至20周待办。",
        "科研阶段报告与学习教材",
        "阶段完成：第1至13周",
        "LifeTwin 早期循环寿命论文",
        "20 周科研项目阶段学习报告",
        "从电池基础、无泄漏数据工程到跨数据集选择性预测的入门教程",
        "当前进度：第 1–13 周正式实验完成；第 14–15 周旧配置停在 Tongji 输入门前；第 16 周 development 图组已完成",
        "V1.3 · 2026-08-23",
        "第一次接触电池寿命预测、机器学习和科研实验的本科生",
        "只采用仓库冻结记录和机器结果；探索性、推断性与待确认结论明确分开",
        "阶段进度报告 + 方法教材 + 后续第14–20周执行地图",
        "阅读目标：读完后，你应能用自己的话解释论文在解决什么问题、数据如何防泄漏、模型怎样训练、风险与区间怎样评价，以及当前证据能够和不能够支持什么。",
        "阶段冻结日期：2026 年 8 月 23 日",
        "LifeTwin 20 周科研项目阶段学习报告",
        "阶段学习报告 · 第 ");

    private static readonly ReportProfile FinalProfile = new(
        "LifeTwin 早期循环寿命论文：20 周科研项目结题与学习总报告（V1 历史阶段教材）",
        "V1 历史探索、当前 A33 校正状态与论文证据边界的完整学习指南",
        "依据冻结机器证据编制的第1至20周历史结题教材；首屏与逐页页眉明确当前A33模型就绪来源0、留出0、无V2模型结果。",
        "科研历史结题报告与学习教材",
        "V1阶段产物完成；A33当前模型就绪来源0、区间内部留出0、无V2模型；JCR Q1未达到",
        "LifeTwin 早期循环寿命论文",
        "20 周科研项目结题与学习总报告（V1 历史阶段教材）",
        "从历史探索结果到 A33 当前科学边界",
        "当前校正：模型就绪开发来源0；区间内部留出0；无V2模型/强基线结果；JCR Q1未达到",
        "V5.0 · 插图与公式排版版 · 2026-08-24",
        "第一次接触电池寿命预测、机器学习和科研论文的本科生",
        "主体仅为V1两来源complete-case历史探索；A33当前模型就绪来源0、留出0、无V2模型结果",
        "V1历史结题教材 + 当前状态校正 + Q1 差距与下一协议路线",
        "抽取任意正文页也应从页眉看出：这是V1历史探索教材，不是A33当前性能证据。Tongji仅有历史聚合资格暴露，个体模型输入、真值和评分关闭，且不是外部验证。",
        "V1 结题日期：2026 年 8 月 23 日；边界更新：2026 年 8 月 24 日",
        "V1历史探索教材｜A33当前模型就绪来源0·留出0·无V2模型",
        "V1历史结题教材 · 第 ");

    public static int Main(string[] args)
    {
        if (args.Length == 2 && args[0] == "--validate")
        {
            return ValidateDocument(Path.GetFullPath(args[1]));
        }

        bool isFinal = args.Length == 3 && args[0] == "--final";
        if ((!isFinal && args.Length != 2) || (isFinal && args.Length != 3))
        {
            Console.Error.WriteLine("Usage: LifeTwinReportBuilder [--final] <input.md> <output.docx>");
            return 2;
        }

        int pathOffset = isFinal ? 1 : 0;
        string inputPath = Path.GetFullPath(args[pathOffset]);
        string outputPath = Path.GetFullPath(args[pathOffset + 1]);
        ReportProfile profile = isFinal ? FinalProfile : StageProfile;

        if (!File.Exists(inputPath))
        {
            Console.Error.WriteLine($"Input Markdown does not exist: {inputPath}");
            return 3;
        }

        Directory.CreateDirectory(Path.GetDirectoryName(outputPath)!);
        if (File.Exists(outputPath))
        {
            File.Delete(outputPath);
        }

        string[] lines = File.ReadAllLines(inputPath, Encoding.UTF8);
        BuildDocument(lines, inputPath, outputPath, profile);

        var info = new FileInfo(outputPath);
        Console.WriteLine($"Created: {outputPath}");
        Console.WriteLine($"Bytes: {info.Length}");
        return 0;
    }

    private static int ValidateDocument(string path)
    {
        if (!File.Exists(path))
        {
            Console.Error.WriteLine($"DOCX does not exist: {path}");
            return 3;
        }

        using var document = WordprocessingDocument.Open(path, isEditable: false);
        var validator = new OpenXmlValidator(FileFormatVersions.Office2013);
        List<ValidationErrorInfo> errors = validator.Validate(document).ToList();

        Console.WriteLine($"OpenXML validation errors: {errors.Count}");
        foreach (ValidationErrorInfo error in errors.Take(100))
        {
            Console.WriteLine(
                $"[{error.ErrorType}] {error.Part?.Uri} {error.Path?.XPath}: {error.Description}");
        }

        return errors.Count == 0 ? 0 : 1;
    }

    private static void BuildDocument(
        string[] lines,
        string sourcePath,
        string outputPath,
        ReportProfile profile)
    {
        using var document = WordprocessingDocument.Create(
            outputPath,
            WordprocessingDocumentType.Document);

        var mainPart = document.AddMainDocumentPart();
        mainPart.Document = new Document(new Body());

        AddStyles(mainPart);
        AddDocumentSettings(mainPart);
        AddFontTable(mainPart);
        AddNumbering(mainPart);

        document.PackageProperties.Title = profile.PackageTitle;
        document.PackageProperties.Subject = profile.PackageSubject;
        document.PackageProperties.Creator = "LifeTwin 项目组（Codex 辅助整理）";
        document.PackageProperties.LastModifiedBy = "LifeTwin 项目组";
        document.PackageProperties.Keywords = "LifeTwin,LFP,电池寿命,早期循环,L80,LODO,选择性预测,不确定性";
        document.PackageProperties.Description = profile.PackageDescription;
        document.PackageProperties.Category = profile.PackageCategory;
        document.PackageProperties.ContentStatus = profile.ContentStatus;
        document.PackageProperties.Created = new DateTime(2026, 8, 23, 0, 0, 0, DateTimeKind.Local);
        document.PackageProperties.Modified = new DateTime(2026, 8, 24, 0, 0, 0, DateTimeKind.Local);

        Body body = mainPart.Document.Body!;
        AppendCover(body, sourcePath, profile);
        body.Append(CreateCoverSectionBreak());

        List<(int Level, string Text)> headings = ExtractTocHeadings(lines);
        AppendTableOfContents(body, headings);
        body.Append(CreatePageBreakParagraph());

        int contentStart = FindContentStart(lines);
        AppendMarkdown(body, lines, contentStart);

        if (profile == FinalProfile)
        {
            string workspaceRoot = Path.GetFullPath(
                Path.Combine(Path.GetDirectoryName(sourcePath)!, "..", ".."));
            AppendHistoricalFigureAppendix(mainPart, body, workspaceRoot);
        }

        (HeaderPart headerPart, FooterPart footerPart) = CreateHeaderAndFooter(mainPart, profile);
        body.Append(CreateFinalSectionProperties(mainPart, headerPart, footerPart));

        _numberingPart?.Numbering?.Save();
        mainPart.Document.Save();
    }

    private static void AppendCover(Body body, string sourcePath, ReportProfile profile)
    {
        body.Append(CreateStyledParagraph("CoverLabel", "LIFETWIN · EARLY-CYCLE LIFETIME RESEARCH"));
        body.Append(CreateStyledParagraph("CoverTitle", profile.CoverTitleLine1));
        body.Append(CreateStyledParagraph("CoverTitle", profile.CoverTitleLine2));
        body.Append(CreateStyledParagraph(
            "CoverSubtitle",
            profile.CoverSubtitle));

        body.Append(CreateCoverRule());
        body.Append(CreateStyledParagraph(
            "CoverStatus",
            profile.CoverStatus));

        // Keep printable/releasable reports independent of the author's local user path.
        // The source file remains hash-bound by the validation record, so a stable
        // repository-relative label is sufficient here.
        const string workspace = "LifeTwin-Competition-Workspace（仓库根目录）";
        var metadata = new List<(string Key, string Value)>
        {
            ("报告版本", profile.Version),
            ("面向读者", profile.Reader),
            ("原始数据", @"D:\LFPData（仓库外，只保留受控派生结果与审计记录）"),
            ("项目工作区", workspace),
            ("证据口径", profile.EvidenceBoundary),
            ("文档用途", profile.Purpose)
        };
        body.Append(CreateKeyValueTable(metadata));

        body.Append(CreateStyledParagraph(
            "CoverNote",
            profile.CoverNote));
        body.Append(CreateStyledParagraph("CoverDate", profile.CoverDate));
    }

    private static Paragraph CreateCoverRule()
    {
        var paragraph = new Paragraph(
            new ParagraphProperties(
                new ParagraphBorders(
                    new BottomBorder
                    {
                        Val = BorderValues.Single,
                        Size = 18,
                        Space = 1,
                        Color = MidBlue
                    }),
                new SpacingBetweenLines { Before = "120", After = "300" }));
        paragraph.Append(new Run(new WpText(" ")));
        return paragraph;
    }

    private static Paragraph CreateCoverSectionBreak()
    {
        var sectionProperties = new SectionProperties(
            new SectionType { Val = SectionMarkValues.NextPage },
            new WpPageSize
            {
                Width = (UInt32Value)(uint)A4WidthDxa,
                Height = (UInt32Value)(uint)A4HeightDxa
            },
            CreatePageMargins());

        return new Paragraph(new ParagraphProperties(sectionProperties));
    }

    private static SectionProperties CreateFinalSectionProperties(
        MainDocumentPart mainPart,
        HeaderPart headerPart,
        FooterPart footerPart)
    {
        return new SectionProperties(
            new HeaderReference
            {
                Type = HeaderFooterValues.Default,
                Id = mainPart.GetIdOfPart(headerPart)
            },
            new FooterReference
            {
                Type = HeaderFooterValues.Default,
                Id = mainPart.GetIdOfPart(footerPart)
            },
            new WpPageSize
            {
                Width = (UInt32Value)(uint)A4WidthDxa,
                Height = (UInt32Value)(uint)A4HeightDxa
            },
            CreatePageMargins(),
            new PageNumberType { Start = 1 });
    }

    private static PageMargin CreatePageMargins() => new()
    {
        Top = PageTopDxa,
        Bottom = PageBottomDxa,
        Left = (UInt32Value)(uint)PageLeftDxa,
        Right = (UInt32Value)(uint)PageRightDxa,
        Header = (UInt32Value)680U,
        Footer = (UInt32Value)720U,
        Gutter = (UInt32Value)0U
    };

    private static (HeaderPart Header, FooterPart Footer) CreateHeaderAndFooter(
        MainDocumentPart mainPart,
        ReportProfile profile)
    {
        var headerPart = mainPart.AddNewPart<HeaderPart>();
        var headerParagraph = new Paragraph(
            new ParagraphProperties(
                new ParagraphBorders(
                    new BottomBorder
                    {
                        Val = BorderValues.Single,
                        Size = 5,
                        Space = 3,
                        Color = "9EBDD7"
                    }),
                new SpacingBetweenLines { After = "0" },
                new Justification { Val = JustificationValues.Right }),
            new Run(
                CreateDirectRunProperties(BodyEastAsiaFont, LatinFont, "18", false, Gray),
                new WpText(profile.HeaderText)));
        headerPart.Header = new Header(headerParagraph);
        headerPart.Header.Save();

        var footerPart = mainPart.AddNewPart<FooterPart>();
        var footerParagraph = new Paragraph(
            new ParagraphProperties(
                new SpacingBetweenLines { Before = "0", After = "0" },
                new Justification { Val = JustificationValues.Center }));
        footerParagraph.Append(new Run(
            CreateDirectRunProperties(BodyEastAsiaFont, LatinFont, "18", false, Gray),
            new WpText(profile.FooterPrefix) { Space = SpaceProcessingModeValues.Preserve }));
        AppendField(footerParagraph, " PAGE ", "1");
        footerParagraph.Append(new Run(
            CreateDirectRunProperties(BodyEastAsiaFont, LatinFont, "18", false, Gray),
            new WpText(" / ") { Space = SpaceProcessingModeValues.Preserve }));
        AppendField(footerParagraph, " NUMPAGES ", "1");
        footerParagraph.Append(new Run(
            CreateDirectRunProperties(BodyEastAsiaFont, LatinFont, "18", false, Gray),
            new WpText(" 页") { Space = SpaceProcessingModeValues.Preserve }));
        footerPart.Footer = new Footer(footerParagraph);
        footerPart.Footer.Save();

        return (headerPart, footerPart);
    }

    private static void AppendField(Paragraph paragraph, string instruction, string cachedValue)
    {
        RunProperties props = CreateDirectRunProperties(
            BodyEastAsiaFont,
            LatinFont,
            "18",
            false,
            Gray);

        paragraph.Append(new Run(
            (RunProperties)props.CloneNode(true),
            new FieldChar { FieldCharType = FieldCharValues.Begin, Dirty = true }));
        paragraph.Append(new Run(
            (RunProperties)props.CloneNode(true),
            new FieldCode(instruction) { Space = SpaceProcessingModeValues.Preserve }));
        paragraph.Append(new Run(
            (RunProperties)props.CloneNode(true),
            new FieldChar { FieldCharType = FieldCharValues.Separate }));
        paragraph.Append(new Run(
            (RunProperties)props.CloneNode(true),
            new WpText(cachedValue)));
        paragraph.Append(new Run(
            (RunProperties)props.CloneNode(true),
            new FieldChar { FieldCharType = FieldCharValues.End }));
    }

    private static void AppendTableOfContents(Body body, IReadOnlyList<(int Level, string Text)> headings)
    {
        var sdt = new SdtBlock();
        sdt.Append(new SdtProperties(
            new SdtAlias { Val = "目录" },
            new Tag { Val = "LifeTwinTOC" },
            new SdtContentDocPartObject(
                new DocPartGallery { Val = "Table of Contents" },
                new DocPartUnique())));

        var content = new SdtContentBlock();
        content.Append(CreateStyledParagraph("TOCHeading", "目 录"));

        var begin = new Paragraph();
        begin.Append(new Run(new FieldChar
        {
            FieldCharType = FieldCharValues.Begin,
            Dirty = true
        }));
        begin.Append(new Run(
            new FieldCode(" TOC \\o \"1-2\" \\h \\z \\u ")
            {
                Space = SpaceProcessingModeValues.Preserve
            }));
        begin.Append(new Run(new FieldChar { FieldCharType = FieldCharValues.Separate }));
        content.Append(begin);

        foreach ((int level, string text) in headings.Where(h => h.Level <= 2))
        {
            content.Append(CreateStyledParagraph(level == 1 ? "TOC1" : "TOC2", text));
        }

        var end = new Paragraph(new Run(new FieldChar { FieldCharType = FieldCharValues.End }));
        content.Append(end);
        sdt.Append(content);
        body.Append(sdt);
        body.Append(CreateStyledParagraph(
            "Note",
            "目录说明：本版页码已在 Microsoft Word 中更新；如修改正文，请重新更新目录字段。"));
    }

    private static List<(int Level, string Text)> ExtractTocHeadings(string[] lines)
    {
        int start = FindContentStart(lines);
        var result = new List<(int Level, string Text)>();
        for (int i = start; i < lines.Length; i++)
        {
            Match match = HeadingRegex().Match(lines[i]);
            if (!match.Success)
            {
                continue;
            }

            int level = match.Groups[1].Value.Length;
            if (level <= 2)
            {
                result.Add((level, StripInlineMarkdown(match.Groups[2].Value.Trim())));
            }
        }
        return result;
    }

    private static int FindContentStart(string[] lines)
    {
        for (int i = 1; i < lines.Length; i++)
        {
            if (lines[i].Trim() == "---")
            {
                return i + 1;
            }
        }
        return 1;
    }

    private static void AppendMarkdown(Body body, string[] lines, int startIndex)
    {
        var paragraphBuffer = new List<string>();
        int currentOrderedListId = 0;
        bool previousWasOrderedList = false;

        void FlushParagraph()
        {
            if (paragraphBuffer.Count == 0)
            {
                return;
            }

            string text = string.Join(" ", paragraphBuffer.Select(p => p.Trim()));
            body.Append(CreateInlineParagraph("Normal", text));
            paragraphBuffer.Clear();
        }

        for (int i = startIndex; i < lines.Length;)
        {
            string raw = lines[i].TrimEnd();
            string trimmed = raw.Trim();

            if (trimmed.Length == 0)
            {
                FlushParagraph();
                previousWasOrderedList = false;
                i++;
                continue;
            }

            if (trimmed == "---")
            {
                FlushParagraph();
                previousWasOrderedList = false;
                i++;
                continue;
            }

            if (trimmed.StartsWith("```", StringComparison.Ordinal))
            {
                FlushParagraph();
                var codeLines = new List<string>();
                i++;
                while (i < lines.Length && !lines[i].TrimStart().StartsWith("```", StringComparison.Ordinal))
                {
                    codeLines.Add(lines[i]);
                    i++;
                }
                if (i < lines.Length)
                {
                    i++;
                }
                body.Append(CreateCodeParagraph(codeLines));
                previousWasOrderedList = false;
                continue;
            }

            if (trimmed == "\\[")
            {
                FlushParagraph();
                var formulaLines = new List<string>();
                i++;
                while (i < lines.Length && lines[i].Trim() != "\\]")
                {
                    formulaLines.Add(lines[i].Trim());
                    i++;
                }
                if (i < lines.Length)
                {
                    i++;
                }
                body.Append(CreateStyledParagraph(
                    "Formula",
                    ConvertFormulaToUnicode(string.Join(" ", formulaLines))));
                previousWasOrderedList = false;
                continue;
            }

            Match heading = HeadingRegex().Match(raw);
            if (heading.Success)
            {
                FlushParagraph();
                int level = Math.Min(3, heading.Groups[1].Value.Length);
                string text = heading.Groups[2].Value.Trim();
                body.Append(CreateInlineParagraph($"Heading{level}", text));
                previousWasOrderedList = false;
                i++;
                continue;
            }

            if (IsTableStart(lines, i))
            {
                FlushParagraph();
                i = AppendMarkdownTable(body, lines, i);
                previousWasOrderedList = false;
                continue;
            }

            if (trimmed.StartsWith(">", StringComparison.Ordinal))
            {
                FlushParagraph();
                var quoteLines = new List<string>();
                while (i < lines.Length && lines[i].TrimStart().StartsWith(">", StringComparison.Ordinal))
                {
                    quoteLines.Add(lines[i].TrimStart().TrimStart('>').TrimStart());
                    i++;
                }
                body.Append(CreateInlineParagraph("Quote", string.Join(" ", quoteLines)));
                previousWasOrderedList = false;
                continue;
            }

            Match listItem = ListItemRegex().Match(raw);
            if (listItem.Success)
            {
                FlushParagraph();
                int indentSpaces = listItem.Groups[1].Value.Replace("\t", "    ", StringComparison.Ordinal).Length;
                int level = Math.Clamp(indentSpaces / 2, 0, 2);
                string marker = listItem.Groups[2].Value;
                string text = listItem.Groups[3].Value.Trim();
                bool ordered = char.IsDigit(marker[0]);

                if (ordered && !previousWasOrderedList)
                {
                    currentOrderedListId = CreateOrderedListInstance();
                }

                body.Append(CreateListParagraph(
                    text,
                    level,
                    ordered ? currentOrderedListId : 1));
                previousWasOrderedList = ordered;
                i++;
                continue;
            }

            paragraphBuffer.Add(raw);
            previousWasOrderedList = false;
            i++;
        }

        FlushParagraph();
    }

    private static bool IsTableStart(string[] lines, int index)
    {
        if (index + 1 >= lines.Length)
        {
            return false;
        }
        if (!lines[index].Trim().StartsWith('|') || !lines[index].Trim().EndsWith('|'))
        {
            return false;
        }

        List<string> separatorCells = SplitTableRow(lines[index + 1]);
        return separatorCells.Count > 0 && separatorCells.All(
            cell => TableSeparatorRegex().IsMatch(cell.Trim()));
    }

    private static int AppendMarkdownTable(Body body, string[] lines, int startIndex)
    {
        List<string> headers = SplitTableRow(lines[startIndex]);
        var rows = new List<List<string>>();
        int i = startIndex + 2;
        while (i < lines.Length)
        {
            string trimmed = lines[i].Trim();
            if (!trimmed.StartsWith('|') || !trimmed.EndsWith('|'))
            {
                break;
            }
            rows.Add(SplitTableRow(lines[i]));
            i++;
        }

        int columns = Math.Max(headers.Count, rows.Count == 0 ? 0 : rows.Max(r => r.Count));
        while (headers.Count < columns)
        {
            headers.Add(string.Empty);
        }
        foreach (List<string> row in rows)
        {
            while (row.Count < columns)
            {
                row.Add(string.Empty);
            }
        }

        body.Append(CreateDataTable(headers, rows));
        body.Append(new Paragraph(
            new ParagraphProperties(new SpacingBetweenLines { Before = "0", After = "0" })));
        return i;
    }

    private static Table CreateDataTable(IReadOnlyList<string> headers, IReadOnlyList<List<string>> rows)
    {
        int[] widths = CalculateColumnWidths(headers, rows);
        string cellFontSize = headers.Count >= 7 ? "16" : headers.Count >= 5 ? "17" : "18";

        var table = new Table();
        table.Append(new TableProperties(
            new TableWidth { Width = "5000", Type = TableWidthUnitValues.Pct },
            new TableJustification { Val = TableRowAlignmentValues.Center },
            new TableBorders(
                new TopBorder { Val = BorderValues.Single, Size = 7, Color = Navy },
                new LeftBorder { Val = BorderValues.Single, Size = 4, Color = BorderGray },
                new BottomBorder { Val = BorderValues.Single, Size = 7, Color = Navy },
                new RightBorder { Val = BorderValues.Single, Size = 4, Color = BorderGray },
                new InsideHorizontalBorder { Val = BorderValues.Single, Size = 4, Color = "C9C9C9" },
                new InsideVerticalBorder { Val = BorderValues.Single, Size = 4, Color = "C9C9C9" }),
            new TableLayout { Type = TableLayoutValues.Fixed },
            new TableCellMarginDefault(
                new TopMargin { Width = "70", Type = TableWidthUnitValues.Dxa },
                new StartMargin { Width = "90", Type = TableWidthUnitValues.Dxa },
                new BottomMargin { Width = "70", Type = TableWidthUnitValues.Dxa },
                new EndMargin { Width = "90", Type = TableWidthUnitValues.Dxa }),
            new TableLook
            {
                Val = "04A0",
                FirstRow = true,
                LastRow = false,
                FirstColumn = false,
                LastColumn = false,
                NoHorizontalBand = true,
                NoVerticalBand = true
            }));

        var grid = new TableGrid();
        foreach (int width in widths)
        {
            grid.Append(new GridColumn { Width = width.ToString() });
        }
        table.Append(grid);

        var headerRow = new TableRow(
            new TableRowProperties(new CantSplit(), new TableHeader()));
        for (int column = 0; column < headers.Count; column++)
        {
            headerRow.Append(CreateTableCell(
                headers[column],
                widths[column],
                MidBlue,
                "FFFFFF",
                true,
                cellFontSize,
                JustificationValues.Center));
        }
        table.Append(headerRow);

        for (int rowIndex = 0; rowIndex < rows.Count; rowIndex++)
        {
            var row = new TableRow(new TableRowProperties(new CantSplit()));
            string fill = rowIndex % 2 == 0 ? "FFFFFF" : VeryLightBlue;
            for (int column = 0; column < headers.Count; column++)
            {
                row.Append(CreateTableCell(
                    rows[rowIndex][column],
                    widths[column],
                    fill,
                    "000000",
                    false,
                    cellFontSize,
                    LooksNumeric(rows[rowIndex][column])
                        ? JustificationValues.Center
                        : JustificationValues.Left));
            }
            table.Append(row);
        }

        return table;
    }

    private static TableCell CreateTableCell(
        string text,
        int width,
        string fill,
        string foreground,
        bool bold,
        string fontSize,
        JustificationValues justification)
    {
        var properties = new TableCellProperties(
            new TableCellWidth { Width = width.ToString(), Type = TableWidthUnitValues.Dxa },
            new Shading
            {
                Val = ShadingPatternValues.Clear,
                Color = "auto",
                Fill = fill
            },
            new TableCellVerticalAlignment { Val = TableVerticalAlignmentValues.Center });

        var paragraph = new Paragraph(
            new ParagraphProperties(
                new SpacingBetweenLines
                {
                    Before = "0",
                    After = "0",
                    Line = "240",
                    LineRule = LineSpacingRuleValues.Auto
                },
                new Indentation { FirstLine = "0", Left = "0", Right = "0" },
                new Justification { Val = justification }));
        AddInlineRuns(paragraph, text, bold, foreground, fontSize);
        return new TableCell(properties, paragraph);
    }

    private static int[] CalculateColumnWidths(
        IReadOnlyList<string> headers,
        IReadOnlyList<List<string>> rows)
    {
        double[] weights = new double[headers.Count];
        for (int column = 0; column < headers.Count; column++)
        {
            int max = DisplayWidth(headers[column]);
            foreach (List<string> row in rows)
            {
                max = Math.Max(max, DisplayWidth(row[column]));
            }
            weights[column] = Math.Clamp(Math.Sqrt(Math.Max(4, max)), 2.2, 6.5);
        }

        double sum = weights.Sum();
        var result = new int[headers.Count];
        int assigned = 0;
        for (int column = 0; column < headers.Count; column++)
        {
            result[column] = column == headers.Count - 1
                ? ContentWidthDxa - assigned
                : (int)Math.Round(ContentWidthDxa * weights[column] / sum);
            assigned += result[column];
        }
        return result;
    }

    private static int DisplayWidth(string value)
    {
        string text = StripInlineMarkdown(value);
        int width = 0;
        foreach (Rune rune in text.EnumerateRunes())
        {
            width += rune.Value > 0xFF ? 2 : 1;
        }
        return width;
    }

    private static bool LooksNumeric(string text)
    {
        string plain = StripInlineMarkdown(text).Trim();
        return Regex.IsMatch(
            plain,
            @"^[+\-−]?(?:\d|\.|,|%|/|\[|\]|\(|\)|≈|≤|≥|–|—|NA|N/A|true|false|通过|失败|待定|未运行|blocked)+$",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
    }

    private static List<string> SplitTableRow(string line)
    {
        string trimmed = line.Trim();
        if (trimmed.StartsWith('|'))
        {
            trimmed = trimmed[1..];
        }
        if (trimmed.EndsWith('|'))
        {
            trimmed = trimmed[..^1];
        }
        return trimmed.Split('|').Select(cell => cell.Trim()).ToList();
    }

    private static Paragraph CreateListParagraph(string text, int level, int numberingId)
    {
        var paragraph = new Paragraph(
            new ParagraphProperties(
                new NumberingProperties(
                    new NumberingLevelReference { Val = level },
                    new NumberingId { Val = numberingId }),
                new SpacingBetweenLines
                {
                    Before = "0",
                    After = "60",
                    Line = "330",
                    LineRule = LineSpacingRuleValues.Auto
                },
                new Indentation { FirstLine = "0" },
                new ContextualSpacing(),
                new Justification { Val = JustificationValues.Left }));
        AddInlineRuns(paragraph, text);
        return paragraph;
    }

    private static Paragraph CreateCodeParagraph(IReadOnlyList<string> lines)
    {
        var paragraph = new Paragraph(
            new ParagraphProperties(new ParagraphStyleId { Val = "CodeBlock" }));
        var run = new Run(CreateDirectRunProperties(
            "微软雅黑",
            "Consolas",
            "18",
            false,
            "333333",
            shading: LightGray));

        for (int i = 0; i < lines.Count; i++)
        {
            run.Append(new WpText(lines[i]) { Space = SpaceProcessingModeValues.Preserve });
            if (i < lines.Count - 1)
            {
                run.Append(new Break());
            }
        }
        if (lines.Count == 0)
        {
            run.Append(new WpText(" "));
        }
        paragraph.Append(run);
        return paragraph;
    }

    private static Paragraph CreatePageBreakParagraph() =>
        new(new Run(new Break { Type = BreakValues.Page }));

    private static Paragraph CreateStyledParagraph(string styleId, string text) =>
        CreateInlineParagraph(styleId, text);

    private static Paragraph CreateInlineParagraph(string styleId, string text)
    {
        var paragraph = new Paragraph(
            new ParagraphProperties(new ParagraphStyleId { Val = styleId }));
        AddInlineRuns(paragraph, text);
        return paragraph;
    }

    private static void AddInlineRuns(
        Paragraph paragraph,
        string markdown,
        bool forceBold = false,
        string? forceColor = null,
        string? forceSize = null)
    {
        markdown = Regex.Replace(markdown, @"\\\((.*?)\\\)", "$1");
        int position = 0;
        while (position < markdown.Length)
        {
            if (position + 1 < markdown.Length && markdown.AsSpan(position).StartsWith("**"))
            {
                int end = markdown.IndexOf("**", position + 2, StringComparison.Ordinal);
                if (end >= 0)
                {
                    AppendTextRun(
                        paragraph,
                        markdown[(position + 2)..end],
                        true,
                        false,
                        forceColor,
                        forceSize);
                    position = end + 2;
                    continue;
                }
            }

            if (markdown[position] == '`')
            {
                int end = markdown.IndexOf('`', position + 1);
                if (end >= 0)
                {
                    AppendTextRun(
                        paragraph,
                        markdown[(position + 1)..end],
                        forceBold,
                        true,
                        forceColor,
                        forceSize);
                    position = end + 1;
                    continue;
                }
            }

            int nextBold = markdown.IndexOf("**", position, StringComparison.Ordinal);
            int nextCode = markdown.IndexOf('`', position);
            int next = new[] { nextBold, nextCode }
                .Where(index => index >= 0)
                .DefaultIfEmpty(markdown.Length)
                .Min();
            if (next == position)
            {
                next++;
            }

            AppendTextRun(
                paragraph,
                markdown[position..next],
                forceBold,
                false,
                forceColor,
                forceSize);
            position = next;
        }

        if (markdown.Length == 0)
        {
            paragraph.Append(new Run(new WpText(string.Empty)));
        }
    }

    private static void AppendTextRun(
        Paragraph paragraph,
        string text,
        bool bold,
        bool code,
        string? forceColor,
        string? forceSize)
    {
        if (text.Length == 0)
        {
            return;
        }

        Run run;
        if (bold || code || forceColor is not null || forceSize is not null)
        {
            run = new Run(CreateDirectRunProperties(
                code ? "微软雅黑" : BodyEastAsiaFont,
                code ? "Consolas" : LatinFont,
                forceSize ?? (code ? "20" : "21"),
                bold,
                forceColor,
                shading: code ? "EDEDED" : null));
        }
        else
        {
            run = new Run();
        }
        run.Append(new WpText(text) { Space = SpaceProcessingModeValues.Preserve });
        paragraph.Append(run);
    }

    private static string StripInlineMarkdown(string markdown)
    {
        string text = BoldStripRegex().Replace(markdown, "$1");
        return text.Replace("`", string.Empty, StringComparison.Ordinal).Trim();
    }

    private static string ConvertFormulaToUnicode(string formula)
    {
        return formula switch
        {
            @"A_p(x)=\operatorname{Dispersion}\{\log L_i:i\in N_k(z_p(x))\}." =>
                "Aₚ(x) = Dispersion{log Lᵢ : i ∈ Nₖ(zₚ(x))}.",
            @"S(x)=\alpha S_{ambiguity}(x)+\beta S_{domain}(x)+\gamma S_{uncertainty}(x)," =>
                "S(x) = α·S_ambiguity(x) + β·S_domain(x) + γ·S_uncertainty(x),",
            @"SOH(c)=\frac{Q(c)}{Q_{ref}}," =>
                "SOH(c) = Q(c) / Q_ref,",
            @"L80=\min\{c:SOH(c)\le 0.8\}." =>
                "L80 = min{c : SOH(c) ≤ 0.8}.",
            @"R(t)=\frac{Q_{discharge}(t)}{Q_{discharge}(1)}." =>
                "R(t) = Q_discharge(t) / Q_discharge(1).",
            @"z_j=\frac{x_j-\mu_j}{\sigma_j}." =>
                "zⱼ = (xⱼ − μⱼ) / σⱼ.",
            @"e_i=|\ln(\widehat{L80}_i)-\ln(L80_i)|." =>
                "eᵢ = |ln(L̂80ᵢ) − ln(L80ᵢ)|.",
            @"R(k)=\frac{1}{k}\sum_{i=1}^{k}e_{(i)}." =>
                "R(k) = (1/k) Σ_{i=1}^k e_(i).",
            @"AURC=\frac{1}{n}\sum_{k=1}^{n}R(k)." =>
                "AURC = (1/n) Σ_{k=1}^n R(k).",
            @"MAD=\operatorname{median}(|y_i-\operatorname{median}(y)|)." =>
                "MAD = median(|yᵢ − median(y)|).",
            @"760\times5\times5\times8=152000." =>
                "760 × 5 × 5 × 8 = 152,000.",
            @"\sum_i(y_i-x_i^T\beta)^2+\lambda\sum_j\beta_j^2." =>
                "Σᵢ(yᵢ − xᵢᵀβ)² + λΣⱼβⱼ².",
            @"\sum_i(y_i-x_i^T\beta)^2+\lambda[(1-r)\|\beta\|_2^2/2+r\|\beta\|_1]." =>
                "Σᵢ(yᵢ − xᵢᵀβ)² + λ[(1 − r)‖β‖₂²/2 + r‖β‖₁].",
            @"d_j=M_{j,\text{candidate}}-M_{j,\text{baseline}}." =>
                "dⱼ = M_{j,candidate} − M_{j,baseline}.",
            @"\Delta=E(d_j)," =>
                "Δ = E(dⱼ),",
            _ => formula
                .Replace(@"\operatorname", string.Empty, StringComparison.Ordinal)
                .Replace(@"\widehat", string.Empty, StringComparison.Ordinal)
                .Replace(@"\frac", string.Empty, StringComparison.Ordinal)
                .Replace(@"\sum", "Σ", StringComparison.Ordinal)
                .Replace(@"\times", "×", StringComparison.Ordinal)
                .Replace(@"\alpha", "α", StringComparison.Ordinal)
                .Replace(@"\beta", "β", StringComparison.Ordinal)
                .Replace(@"\gamma", "γ", StringComparison.Ordinal)
                .Replace(@"\lambda", "λ", StringComparison.Ordinal)
                .Replace(@"\Delta", "Δ", StringComparison.Ordinal)
                .Replace(@"\mu", "μ", StringComparison.Ordinal)
                .Replace(@"\sigma", "σ", StringComparison.Ordinal)
                .Replace(@"\le", "≤", StringComparison.Ordinal)
                .Replace(@"\in", "∈", StringComparison.Ordinal)
                .Replace(@"\ln", "ln", StringComparison.Ordinal)
                .Replace(@"\log", "log", StringComparison.Ordinal)
                .Replace(@"\", string.Empty, StringComparison.Ordinal)
        };
    }

    private static void AppendHistoricalFigureAppendix(
        MainDocumentPart mainPart,
        Body body,
        string workspaceRoot)
    {
        var figures = new (string FileName, string Title, string Caption)[]
        {
            (
                "fig1_evidence_roles.png",
                "附图 1：数据证据角色与两来源边界",
                "V1 数据角色和样本口径示意；图内 p50/p100 数量属于历史两来源开发审计，不是 A33 当前模型就绪来源。"),
            (
                "fig2_model_baselines.png",
                "附图 2：候选模型与基线诊断",
                "V1 候选模型误差诊断；极端误差同时提示数值外推问题，不能据此声称跨来源模型可靠。"),
            (
                "fig3_risk_coverage.png",
                "附图 3：风险—覆盖结果与不可识别性",
                "V1 选择性预测开发结果；p50 联合分数不可识别，图示不得解释为有效连续风险排序。"),
            (
                "fig4_interval_coverage_width.png",
                "附图 4：名义区间覆盖与宽度",
                "V1 complete-case 名义区间诊断；欠覆盖是校准不足证据，不是 A33 区间删失主任务结果。"),
            (
                "fig5_robustness_and_stability.png",
                "附图 5：冻结小扰动下的稳定性",
                "V1 冻结小扰动审计；平均指标变化较小只表示稳定性，不能把稳定地表现不佳写成可靠。"),
            (
                "fig6_failure_chain.png",
                "附图 6：观察事实与可能机制的证据图",
                "V1 失败模式证据图；实线表示观察事实，推测连接不构成已证明因果机制。")
        };

        string figureDirectory = Path.Combine(
            workspaceRoot,
            "research",
            "early_cycle_shift",
            "week16_outputs",
            "core_figures_v4_a1");

        foreach ((string fileName, _, _) in figures)
        {
            string imagePath = Path.Combine(figureDirectory, fileName);
            if (!File.Exists(imagePath))
            {
                throw new FileNotFoundException("Historical core figure is missing.", imagePath);
            }
        }

        body.Append(CreatePageBreakParagraph());
        body.Append(CreateInlineParagraph("Heading1", "附录：六张核心图（V1 历史探索证据）"));
        body.Append(CreateInlineParagraph(
            "Quote",
            "V1_HISTORICAL_EXPLORATORY：本附录全部图形来自两来源 complete-case 历史开发审计。A33 当前校正后模型就绪开发来源为 0、区间内部留出为 0，尚无 V2 模型、强基线或外部验证结果。"));

        for (int index = 0; index < figures.Length; index++)
        {
            if (index > 0)
            {
                body.Append(CreatePageBreakParagraph());
            }

            (string fileName, string title, string caption) = figures[index];
            body.Append(CreateInlineParagraph("Heading2", title));
            body.Append(CreateInlineParagraph(
                "FigureBoundary",
                "V1_HISTORICAL_EXPLORATORY｜two-source development｜complete-case｜非 A33 当前性能或外部验证"));
            body.Append(CreateImageParagraph(
                mainPart,
                Path.Combine(figureDirectory, fileName),
                $"{title}；V1 历史探索证据图"));
            body.Append(CreateInlineParagraph(
                "FigureCaption",
                $"{title}。{caption} 数据源：LifeTwin V1 冻结开发输出；证据等级：历史探索。"));
        }
    }

    private static Paragraph CreateImageParagraph(
        MainDocumentPart mainPart,
        string imagePath,
        string altText)
    {
        ImagePart imagePart = mainPart.AddImagePart(ImagePartType.Png);
        using (FileStream stream = File.OpenRead(imagePath))
        {
            imagePart.FeedData(stream);
        }

        (int pixelWidth, int pixelHeight) = ReadPngDimensions(imagePath);
        const long emuPerPixelAt96Dpi = 9525L;
        long naturalWidth = pixelWidth * emuPerPixelAt96Dpi;
        long naturalHeight = pixelHeight * emuPerPixelAt96Dpi;
        long maxWidth = ContentWidthDxa * 635L;
        long maxHeight = (long)(7.15 * 914400L);
        double scale = Math.Min(
            (double)maxWidth / naturalWidth,
            (double)maxHeight / naturalHeight);
        long width = (long)Math.Round(naturalWidth * scale);
        long height = (long)Math.Round(naturalHeight * scale);

        string relationshipId = mainPart.GetIdOfPart(imagePart);
        uint imageId = _nextImageId++;
        var picture = new PIC.Picture(
            new PIC.NonVisualPictureProperties(
                new PIC.NonVisualDrawingProperties
                {
                    Id = imageId,
                    Name = Path.GetFileName(imagePath),
                    Description = altText
                },
                new PIC.NonVisualPictureDrawingProperties(
                    new A.PictureLocks { NoChangeAspect = true })),
            new PIC.BlipFill(
                new A.Blip
                {
                    Embed = relationshipId,
                    CompressionState = A.BlipCompressionValues.Print
                },
                new A.Stretch(new A.FillRectangle())),
            new PIC.ShapeProperties(
                new A.Transform2D(
                    new A.Offset { X = 0L, Y = 0L },
                    new A.Extents { Cx = width, Cy = height }),
                new A.PresetGeometry(new A.AdjustValueList())
                {
                    Preset = A.ShapeTypeValues.Rectangle
                }));

        var inline = new DW.Inline(
            new DW.Extent { Cx = width, Cy = height },
            new DW.EffectExtent
            {
                LeftEdge = 0L,
                TopEdge = 0L,
                RightEdge = 0L,
                BottomEdge = 0L
            },
            new DW.DocProperties
            {
                Id = imageId,
                Name = $"LifeTwin figure {imageId}",
                Description = altText
            },
            new DW.NonVisualGraphicFrameDrawingProperties(
                new A.GraphicFrameLocks { NoChangeAspect = true }),
            new A.Graphic(
                new A.GraphicData(picture)
                {
                    Uri = "http://schemas.openxmlformats.org/drawingml/2006/picture"
                }))
        {
            DistanceFromTop = 0U,
            DistanceFromBottom = 0U,
            DistanceFromLeft = 0U,
            DistanceFromRight = 0U
        };

        return new Paragraph(
            new ParagraphProperties(
                new KeepLines(),
                new SpacingBetweenLines { Before = "80", After = "80" },
                new Justification { Val = JustificationValues.Center }),
            new Run(new WpDrawing(inline)));
    }

    private static (int Width, int Height) ReadPngDimensions(string path)
    {
        Span<byte> header = stackalloc byte[24];
        using FileStream stream = File.OpenRead(path);
        int bytesRead = stream.Read(header);
        if (bytesRead != header.Length ||
            header[0] != 0x89 ||
            header[1] != 0x50 ||
            header[2] != 0x4E ||
            header[3] != 0x47)
        {
            throw new InvalidDataException($"Expected a PNG image: {path}");
        }

        int width = BinaryPrimitives.ReadInt32BigEndian(header[16..20]);
        int height = BinaryPrimitives.ReadInt32BigEndian(header[20..24]);
        if (width <= 0 || height <= 0)
        {
            throw new InvalidDataException($"PNG dimensions are invalid: {path}");
        }
        return (width, height);
    }

    private static Table CreateKeyValueTable(IReadOnlyList<(string Key, string Value)> metadata)
    {
        int keyWidth = 1800;
        int valueWidth = ContentWidthDxa - keyWidth;
        var table = new Table(
            new TableProperties(
                new TableWidth { Width = "5000", Type = TableWidthUnitValues.Pct },
                new TableJustification { Val = TableRowAlignmentValues.Center },
                new TableBorders(
                    new TopBorder { Val = BorderValues.Single, Size = 4, Color = "B8CCE4" },
                    new LeftBorder { Val = BorderValues.Single, Size = 4, Color = "B8CCE4" },
                    new BottomBorder { Val = BorderValues.Single, Size = 4, Color = "B8CCE4" },
                    new RightBorder { Val = BorderValues.Single, Size = 4, Color = "B8CCE4" },
                    new InsideHorizontalBorder { Val = BorderValues.Single, Size = 4, Color = "D9E2F3" },
                    new InsideVerticalBorder { Val = BorderValues.Single, Size = 4, Color = "D9E2F3" }),
                new TableLayout { Type = TableLayoutValues.Fixed },
                new TableCellMarginDefault(
                    new TopMargin { Width = "110", Type = TableWidthUnitValues.Dxa },
                    new StartMargin { Width = "120", Type = TableWidthUnitValues.Dxa },
                    new BottomMargin { Width = "110", Type = TableWidthUnitValues.Dxa },
                    new EndMargin { Width = "120", Type = TableWidthUnitValues.Dxa })),
            new TableGrid(
                new GridColumn { Width = keyWidth.ToString() },
                new GridColumn { Width = valueWidth.ToString() }));

        for (int i = 0; i < metadata.Count; i++)
        {
            var row = new TableRow(new TableRowProperties(new CantSplit()));
            row.Append(CreateTableCell(
                metadata[i].Key,
                keyWidth,
                LightBlue,
                Navy,
                true,
                "19",
                JustificationValues.Center));
            row.Append(CreateTableCell(
                metadata[i].Value,
                valueWidth,
                i % 2 == 0 ? "FFFFFF" : "F8FBFE",
                "333333",
                false,
                "19",
                JustificationValues.Left));
            table.Append(row);
        }
        return table;
    }

    private static void AddStyles(MainDocumentPart mainPart)
    {
        var part = mainPart.AddNewPart<StyleDefinitionsPart>();
        var styles = new Styles();

        styles.Append(new DocDefaults(
            new RunPropertiesDefault(
                new RunPropertiesBaseStyle(
                    new RunFonts
                    {
                        Ascii = LatinFont,
                        HighAnsi = LatinFont,
                        EastAsia = BodyEastAsiaFont,
                        ComplexScript = LatinFont
                    },
                    new FontSize { Val = "21" },
                    new FontSizeComplexScript { Val = "21" },
                    new Languages { Val = "en-US", EastAsia = "zh-CN" })),
            new ParagraphPropertiesDefault(
                new ParagraphPropertiesBaseStyle(
                    new WidowControl(),
                    new SpacingBetweenLines
                    {
                        Before = "0",
                        After = "0",
                        Line = "360",
                        LineRule = LineSpacingRuleValues.Auto
                    }))));

        styles.Append(CreateParagraphStyle(
            "Normal",
            "正文",
            null,
            true,
            new StyleParagraphProperties(
                new WidowControl(),
                new SpacingBetweenLines
                {
                    Before = "0",
                    After = "100",
                    Line = "360",
                    LineRule = LineSpacingRuleValues.Auto
                },
                new Indentation { FirstLine = "420" },
                new Justification { Val = JustificationValues.Both }),
            CreateStyleRunProperties(BodyEastAsiaFont, LatinFont, "21", false, "000000")));

        styles.Append(CreateParagraphStyle(
            "CoverLabel",
            "封面标签",
            "Normal",
            false,
            new StyleParagraphProperties(
                new SpacingBetweenLines { Before = "180", After = "560" },
                new Indentation { FirstLine = "0" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties("微软雅黑", "Arial", "20", true, MidBlue)));

        styles.Append(CreateParagraphStyle(
            "CoverTitle",
            "封面标题",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepNext(),
                new KeepLines(),
                new SpacingBetweenLines { Before = "0", After = "120", Line = "720", LineRule = LineSpacingRuleValues.Exact },
                new Indentation { FirstLine = "0" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties(HeadingEastAsiaFont, "Arial", "56", true, Navy)));

        styles.Append(CreateParagraphStyle(
            "CoverSubtitle",
            "封面副标题",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepNext(),
                new SpacingBetweenLines { Before = "180", After = "80", Line = "420", LineRule = LineSpacingRuleValues.Exact },
                new Indentation { FirstLine = "0" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties("楷体", LatinFont, "28", false, Gray)));

        styles.Append(CreateParagraphStyle(
            "CoverStatus",
            "封面状态",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepNext(),
                new Shading { Val = ShadingPatternValues.Clear, Fill = LightBlue, Color = "auto" },
                new SpacingBetweenLines { Before = "0", After = "260", Line = "360", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "180", Right = "180" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties("微软雅黑", LatinFont, "21", true, Navy)));

        styles.Append(CreateParagraphStyle(
            "CoverNote",
            "封面说明",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepLines(),
                new ParagraphBorders(new LeftBorder { Val = BorderValues.Single, Size = 12, Space = 6, Color = MidBlue }),
                new Shading { Val = ShadingPatternValues.Clear, Fill = "F5F9FC", Color = "auto" },
                new SpacingBetweenLines { Before = "260", After = "80", Line = "340", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "220", Right = "120" },
                new Justification { Val = JustificationValues.Left }),
            CreateStyleRunProperties("微软雅黑", LatinFont, "20", false, "3F3F3F")));

        styles.Append(CreateParagraphStyle(
            "CoverDate",
            "封面日期",
            "Normal",
            false,
            new StyleParagraphProperties(
                new SpacingBetweenLines { Before = "360", After = "0" },
                new Indentation { FirstLine = "0" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties(BodyEastAsiaFont, LatinFont, "20", false, Gray)));

        styles.Append(CreateHeadingStyle("Heading1", "一级标题", 0, "36", true, true, Navy, "420", "180"));
        styles.Append(CreateHeadingStyle("Heading2", "二级标题", 1, "29", false, true, Blue, "300", "120"));
        styles.Append(CreateHeadingStyle("Heading3", "三级标题", 2, "24", false, true, "365F91", "220", "80"));

        styles.Append(CreateParagraphStyle(
            "TOCHeading",
            "目录标题",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepNext(),
                new KeepLines(),
                new SpacingBetweenLines { Before = "120", After = "300" },
                new Indentation { FirstLine = "0" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties(HeadingEastAsiaFont, "Arial", "36", true, Navy)));

        styles.Append(CreateTocStyle("TOC1", "目录 1", 0, "21", true));
        styles.Append(CreateTocStyle("TOC2", "目录 2", 320, "20", false));

        styles.Append(CreateParagraphStyle(
            "Quote",
            "引文",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepLines(),
                new ParagraphBorders(new LeftBorder { Val = BorderValues.Single, Size = 14, Space = 7, Color = MidBlue }),
                new Shading { Val = ShadingPatternValues.Clear, Fill = VeryLightBlue, Color = "auto" },
                new SpacingBetweenLines { Before = "100", After = "140", Line = "340", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "280", Right = "180" },
                new Justification { Val = JustificationValues.Left }),
            CreateStyleRunProperties("楷体", LatinFont, "22", true, Navy)));

        styles.Append(CreateParagraphStyle(
            "CodeBlock",
            "代码块",
            "Normal",
            false,
            new StyleParagraphProperties(
                new ParagraphBorders(
                    new TopBorder { Val = BorderValues.Single, Size = 3, Space = 4, Color = "D0D0D0" },
                    new LeftBorder { Val = BorderValues.Single, Size = 3, Space = 4, Color = "D0D0D0" },
                    new BottomBorder { Val = BorderValues.Single, Size = 3, Space = 4, Color = "D0D0D0" },
                    new RightBorder { Val = BorderValues.Single, Size = 3, Space = 4, Color = "D0D0D0" }),
                new Shading { Val = ShadingPatternValues.Clear, Fill = LightGray, Color = "auto" },
                new SpacingBetweenLines { Before = "80", After = "120", Line = "260", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "180", Right = "120" },
                new Justification { Val = JustificationValues.Left }),
            CreateStyleRunProperties("微软雅黑", "Consolas", "18", false, "333333")));

        styles.Append(CreateParagraphStyle(
            "Formula",
            "公式",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepLines(),
                new SpacingBetweenLines { Before = "120", After = "160", Line = "340", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "120", Right = "120" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties(BodyEastAsiaFont, "Cambria Math", "22", false, "1F1F1F")));

        styles.Append(CreateParagraphStyle(
            "FigureBoundary",
            "图证据边界",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepNext(),
                new KeepLines(),
                new Shading { Val = ShadingPatternValues.Clear, Fill = "FFF2CC", Color = "auto" },
                new SpacingBetweenLines { Before = "40", After = "80", Line = "280", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "120", Right = "120" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties("微软雅黑", LatinFont, "17", true, "7F6000")));

        styles.Append(CreateParagraphStyle(
            "FigureCaption",
            "图注",
            "Normal",
            false,
            new StyleParagraphProperties(
                new KeepLines(),
                new SpacingBetweenLines { Before = "40", After = "120", Line = "290", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "140", Right = "140" },
                new Justification { Val = JustificationValues.Center }),
            CreateStyleRunProperties(BodyEastAsiaFont, LatinFont, "18", false, "4F4F4F")));

        styles.Append(CreateParagraphStyle(
            "Note",
            "提示",
            "Normal",
            false,
            new StyleParagraphProperties(
                new Shading { Val = ShadingPatternValues.Clear, Fill = "FFF2CC", Color = "auto" },
                new SpacingBetweenLines { Before = "100", After = "160", Line = "320", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = "160", Right = "160" },
                new Justification { Val = JustificationValues.Left }),
            CreateStyleRunProperties("微软雅黑", LatinFont, "19", false, "7F6000")));

        part.Styles = styles;
        part.Styles.Save();
    }

    private static Style CreateHeadingStyle(
        string id,
        string name,
        int outlineLevel,
        string size,
        bool pageBreakBefore,
        bool bold,
        string color,
        string before,
        string after)
    {
        var pPr = new StyleParagraphProperties(new KeepNext(), new KeepLines());
        if (pageBreakBefore)
        {
            pPr.Append(new PageBreakBefore());
        }
        pPr.Append(
            new SpacingBetweenLines { Before = before, After = after },
            new Indentation { FirstLine = "0", Left = "0", Right = "0" },
            new Justification { Val = JustificationValues.Left },
            new OutlineLevel { Val = outlineLevel });

        return CreateParagraphStyle(
            id,
            name,
            "Normal",
            false,
            pPr,
            CreateStyleRunProperties(HeadingEastAsiaFont, "Arial", size, bold, color));
    }

    private static Style CreateTocStyle(string id, string name, int indent, string size, bool bold)
    {
        var tabs = new Tabs(new TabStop
        {
            Val = TabStopValues.Right,
            Leader = TabStopLeaderCharValues.Dot,
            Position = ContentWidthDxa
        });

        return CreateParagraphStyle(
            id,
            name,
            "Normal",
            false,
            new StyleParagraphProperties(
                tabs,
                new SpacingBetweenLines { Before = "0", After = "60", Line = "300", LineRule = LineSpacingRuleValues.Auto },
                new Indentation { FirstLine = "0", Left = indent.ToString() },
                new Justification { Val = JustificationValues.Left }),
            CreateStyleRunProperties(BodyEastAsiaFont, LatinFont, size, bold, bold ? Navy : "333333"));
    }

    private static Style CreateParagraphStyle(
        string id,
        string name,
        string? basedOn,
        bool isDefault,
        StyleParagraphProperties paragraphProperties,
        StyleRunProperties runProperties)
    {
        var style = new Style
        {
            Type = StyleValues.Paragraph,
            StyleId = id,
            Default = isDefault,
            CustomStyle = id is not ("Normal" or "Heading1" or "Heading2" or "Heading3" or "TOC1" or "TOC2")
        };
        style.Append(new StyleName { Val = name });
        if (basedOn is not null)
        {
            style.Append(new BasedOn { Val = basedOn });
        }
        style.Append(new NextParagraphStyle { Val = "Normal" });
        style.Append(new UIPriority { Val = id.StartsWith("Heading", StringComparison.Ordinal) ? 9 : 20 });
        style.Append(new PrimaryStyle());
        style.Append(paragraphProperties);
        style.Append(runProperties);
        return style;
    }

    private static StyleRunProperties CreateStyleRunProperties(
        string eastAsia,
        string ascii,
        string size,
        bool bold,
        string? color)
    {
        var properties = new StyleRunProperties(
            new RunFonts
            {
                Ascii = ascii,
                HighAnsi = ascii,
                EastAsia = eastAsia,
                ComplexScript = ascii
            });
        if (bold)
        {
            properties.Append(new Bold(), new BoldComplexScript());
        }
        if (color is not null)
        {
            properties.Append(new WpColor { Val = color });
        }
        properties.Append(
            new FontSize { Val = size },
            new FontSizeComplexScript { Val = size },
            new Languages { Val = "en-US", EastAsia = "zh-CN" });
        return properties;
    }

    private static RunProperties CreateDirectRunProperties(
        string eastAsia,
        string ascii,
        string size,
        bool bold,
        string? color,
        bool italic = false,
        string? shading = null)
    {
        var properties = new RunProperties(
            new RunFonts
            {
                Ascii = ascii,
                HighAnsi = ascii,
                EastAsia = eastAsia,
                ComplexScript = ascii
            });
        if (bold)
        {
            properties.Append(new Bold(), new BoldComplexScript());
        }
        if (italic)
        {
            properties.Append(new Italic(), new ItalicComplexScript());
        }
        if (color is not null)
        {
            properties.Append(new WpColor { Val = color });
        }
        properties.Append(
            new FontSize { Val = size },
            new FontSizeComplexScript { Val = size });
        if (shading is not null)
        {
            properties.Append(new Shading
            {
                Val = ShadingPatternValues.Clear,
                Fill = shading,
                Color = "auto"
            });
        }
        return properties;
    }

    private static void AddDocumentSettings(MainDocumentPart mainPart)
    {
        var part = mainPart.AddNewPart<DocumentSettingsPart>();
        part.Settings = new Settings(
            new Zoom { Percent = "100" },
            new ProofState { Spelling = ProofingStateValues.Clean, Grammar = ProofingStateValues.Clean },
            new DefaultTabStop { Val = 420 },
            new CharacterSpacingControl { Val = CharacterSpacingValues.DoNotCompress },
            new UpdateFieldsOnOpen { Val = true },
            new Compatibility(
                new CompatibilitySetting
                {
                    Name = CompatSettingNameValues.CompatibilityMode,
                    Uri = "http://schemas.microsoft.com/office/word",
                    Val = "15"
                },
                new CompatibilitySetting
                {
                    Name = CompatSettingNameValues.OverrideTableStyleFontSizeAndJustification,
                    Uri = "http://schemas.microsoft.com/office/word",
                    Val = "1"
                }));
        part.Settings.Save();
    }

    private static void AddFontTable(MainDocumentPart mainPart)
    {
        var part = mainPart.AddNewPart<FontTablePart>();
        part.Fonts = new Fonts(
            CreateFont(BodyEastAsiaFont, FontFamilyValues.Roman),
            CreateFont(HeadingEastAsiaFont, FontFamilyValues.Swiss),
            CreateFont("微软雅黑", FontFamilyValues.Swiss),
            CreateFont("楷体", FontFamilyValues.Roman),
            CreateFont(LatinFont, FontFamilyValues.Roman),
            CreateFont("Arial", FontFamilyValues.Swiss),
            CreateFont("Consolas", FontFamilyValues.Modern),
            CreateFont("Cambria Math", FontFamilyValues.Roman));
        part.Fonts.Save();
    }

    private static Font CreateFont(string name, FontFamilyValues family) =>
        new(new FontFamily { Val = family }) { Name = name };

    private static void AddNumbering(MainDocumentPart mainPart)
    {
        _numberingPart = mainPart.AddNewPart<NumberingDefinitionsPart>();
        var numbering = new Numbering();

        var bullet = new AbstractNum(new MultiLevelType { Val = MultiLevelValues.HybridMultilevel })
        {
            AbstractNumberId = 1
        };
        string[] bulletCharacters = ["•", "○", "▪"];
        for (int level = 0; level < 3; level++)
        {
            bullet.Append(new Level(
                new StartNumberingValue { Val = 1 },
                new NumberingFormat { Val = NumberFormatValues.Bullet },
                new LevelText { Val = bulletCharacters[level] },
                new LevelJustification { Val = LevelJustificationValues.Left },
                new ParagraphProperties(
                    new Indentation
                    {
                        Left = (540 + level * 420).ToString(),
                        Hanging = "300"
                    }),
                new NumberingSymbolRunProperties(
                    new RunFonts
                    {
                        Ascii = "Segoe UI Symbol",
                        HighAnsi = "Segoe UI Symbol",
                        EastAsia = "微软雅黑"
                    }))
            { LevelIndex = level });
        }

        var decimalList = new AbstractNum(new MultiLevelType { Val = MultiLevelValues.Multilevel })
        {
            AbstractNumberId = 2
        };
        string[] levelText = ["%1.", "%1.%2.", "%1.%2.%3."];
        for (int level = 0; level < 3; level++)
        {
            decimalList.Append(new Level(
                new StartNumberingValue { Val = 1 },
                new NumberingFormat { Val = NumberFormatValues.Decimal },
                new LevelText { Val = levelText[level] },
                new LevelJustification { Val = LevelJustificationValues.Left },
                new ParagraphProperties(
                    new Indentation
                    {
                        Left = (620 + level * 520).ToString(),
                        Hanging = "360"
                    }))
            { LevelIndex = level });
        }

        numbering.Append(bullet, decimalList);
        numbering.Append(new NumberingInstance(new AbstractNumId { Val = 1 }) { NumberID = 1 });
        _numberingPart.Numbering = numbering;
    }

    private static int CreateOrderedListInstance()
    {
        if (_numberingPart?.Numbering is null)
        {
            throw new InvalidOperationException("Numbering part has not been initialized.");
        }

        int id = _nextNumberingId++;
        _numberingPart.Numbering.Append(new NumberingInstance(
            new AbstractNumId { Val = 2 },
            new LevelOverride(new StartOverrideNumberingValue { Val = 1 }) { LevelIndex = 0 })
        { NumberID = id });
        return id;
    }

    [GeneratedRegex(@"^(#{1,3})\s+(.+?)\s*$", RegexOptions.CultureInvariant)]
    private static partial Regex HeadingRegex();

    [GeneratedRegex(@"^(\s*)([-*+]|\d+\.)\s+(.+?)\s*$", RegexOptions.CultureInvariant)]
    private static partial Regex ListItemRegex();

    [GeneratedRegex(@"^:?-{3,}:?$", RegexOptions.CultureInvariant)]
    private static partial Regex TableSeparatorRegex();

    [GeneratedRegex(@"\*\*(.+?)\*\*", RegexOptions.CultureInvariant)]
    private static partial Regex BoldStripRegex();
}
