// Topic pages (/topics/<slug>/): one question people search for, and what the papers in the library found on it. The words
// under "Our summary" are ours, written with AI from the papers named here (their abstracts, and the full text where we hold
// it). Quotes are the papers' own words, exactly as in the stored abstracts (backend/tests/api/test_topics.py checks every
// one). Titles, years, links and each record's status are read from the data when the site is built, never typed here.
export interface TopicPaper { wid: string; quote: string }
export interface TopicSide { says: string; papers: TopicPaper[] }
/** A figure with its source beside it. `value` is copied from the paper's stored abstract, character for character. */
export interface TopicNumber { wid: string; value: string; what: string }
/** A study the page mentions without quoting it, with its main result in one or two sentences of ours. `wid`: a paper in one of our
 *  libraries, so its title and year come from the data. Otherwise its title, year and DOI, and the page says we do not hold it. */
export type TopicStudy = { says: string } & ({ wid: string } | { title: string; year: number; url: string });
export interface Topic {
  slug: string; library: string; question: string;
  /** 40 to 60 words that make sense on their own; its opening sentences are the page's search snippet */
  answer: string;
  numbers: TopicNumber[];
  /** up to three related questions, answered from the evidence on the page and nothing else */
  asked: Array<{ q: string; a: string }>;
  /** four questions for a class, on the class sheet (/topics/<slug>/class-sheet/); they ask, and state nothing new */
  discuss: [string, string, string, string];
  /** YYYY-MM-DD: when the page came out, and when its words last changed. Typed by hand, never the build date. */
  published: string; updated: string;
  /** at least two groups of papers; the quoted papers may come from anywhere in the page's library */
  sides: TopicSide[];
  also?: TopicStudy[];
  /** these, `asked` and a number's `what` may link a study: [words](W123) or [words](https://…) (components/Linked.tsx) */
  differ: string[]; unknown: string[];
  /** the question records behind the page */
  records: string[];
}

export const TOPICS: Topic[] = [
  {
    slug: "ultra-processed-food-heart-disease", library: "ultra-processed-foods-health",
    question: "Is ultra-processed food linked to heart disease deaths?",
    answer: "Many studies link ultra-processed food to more deaths from heart and blood-vessel disease, but not all do. In people who eat the most, a 2021 review put such deaths 50% higher, and a 2025 Australian study 19%. A study of 114,064 US health workers found no link. Such studies only observe people, so they cannot prove cause.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W4206793787", value: "HR = 1.50", what: "Cardiovascular deaths in people who eat the most, against those who eat the least: 50% higher. One US study seems to drive this figure." },
      { wid: "W4206793787", value: "HR = 1.66", what: "Deaths from heart disease alone: 66% higher, from just two studies." },
      { wid: "W4399654140", value: "126,842", what: "People in a UK study, followed for about nine years, that linked ultra-processed food to higher cardiovascular risk and deaths." },
      { wid: "W4396779463", value: "74 563 women and 39 501 men", what: "US health workers followed for about three decades. No link with cardiovascular deaths was found." },
    ],
    asked: [
      { q: "Is ultra-processed food proven to cause heart disease?", a: "No. The studies behind this page observed people and did not change their diets. People who eat a lot of this food may differ in other ways, such as the quality of their whole diet. None of the papers here is a trial that changed people’s diets for years." },
      { q: "Which ultra-processed foods show the strongest link?", a: "Processed meat stands out in two papers on overlapping groups of US health workers. One linked ready-to-eat meat, poultry and seafood products with deaths. The other linked processed meat and sweetened drinks with more cardiovascular disease, but breads and cereals, yoghurt and dairy desserts, and savoury snacks with less." },
      { q: "Is there a safe amount?", a: "No safe amount has been shown. One US study saw no clear link with cardiovascular deaths below about 2.4 servings a day, but a 2021 review found that risk rose steadily with intake. A 2024 review found about 5% more risk of cardiovascular death for each extra 50 g a day." },
    ],
    discuss: [
      "The studies on both sides watched what people ate and what happened later. What can a study like that show, and what can it not show?",
      "Some of the papers reuse the same studies. Why does that matter when you count how many papers are on each side?",
      "People who eat a lot of ultra-processed food may differ from others in other ways. Which differences would you want to measure, and why?",
      "Design a study that could show whether the processing itself matters. What would make it hard to run?",
    ],
    sides: [
      { says: "High intake goes with more cardiovascular deaths or disease", papers: [
        { wid: "W4392600894", quote: "convincing evidence (class I) supported direct associations between greater ultra-processed food exposure and higher risks of incident cardiovascular disease related mortality (risk ratio 1.50, 95% confidence interval 1.37 to 1.63; GRADE=very low)" },
        { wid: "W4391883887", quote: "Moderate certainty of evidence was found for all-cause mortality (Summary Risk Ratio per 50 g: 1.02; 95% confidence Interval (CI): 1.01, 1.03), cardiovascular disease incidence and mortality (per 50 g/d: 1.04; 95% CI: 1.02, 1.06, and 1.05; 95% CI: 1.01, 1.08)" },
        { wid: "W4206793787", quote: "Our results showed that UPF consumption was related to an enhanced risk of all-cause mortality (HR = 1.21; 95% CI: 1.13, 1.30; I2 = 21.9%; p < 0.001), cardiovascular diseases (CVDs)-cause mortality (HR = 1.50; 95% CI: 1.37, 1.63; I2 = 0.0%; p < 0.001)" },
        { wid: "W4402126601", quote: "Meta-analysing 22 prospective studies showed that total UPF intake at the highest category (vs. lowest) was associated with 17% (11%-24%), 23% (12%-34%), and 9% (3%-15%) higher CVD, CHD, and stroke risk." },
        { wid: "W4399654140", quote: "The contribution of all UPF was linked to higher CVD risk and mortality" },
        { wid: "W4297687935", quote: "The hazard ratios were 1.19 (1.05 to 1.36; absolute risk difference 9.7%, 5.0% to 14.3%) and 1.27 (1.02 to 1.58; 5.0%, 1.2% to 8.8%), respectively, for all cause and cardiovascular mortality when the two extreme categories of ultra-processed food intake were compared." },
        { wid: "W3124608917", quote: "High consumption of ultra-processed foods is associated with increased risks of overall cardiovascular and heart disease mortality." }] },
      { says: "No link with cardiovascular deaths", papers: [
        { wid: "W4396779463", quote: "No associations were found for cancer or cardiovascular mortality." },
        { wid: "W2917808568", quote: "No association with CVD mortality was observed (P-trend=0·86)." }] },
    ],
    also: [
      { wid: "W4411640277", says: "Among 39,544 Australian adults, followed for a median of 25 years, those who ate the most had 19% more cardiovascular deaths than those who ate the least." },
      { wid: "W4391873360", says: "A 2024 review found about 2% more heart and blood-vessel events for each extra 10% of this food in the diet by weight." },
      { wid: "W4408117690", says: "A 2025 review of studies that followed people looked at deaths from any cause, not heart disease alone. They were 15% higher in people who ate the most." },
    ],
    differ: [
      "These are not all separate findings. The study of 91,891 US adults (2021) is one of the four studies behind the 2021 review’s figure for cardiovascular deaths. The review’s range (1.37 to 1.63) is almost the same as that study’s own (1.36 to 1.64), so that one study seems to drive the result.",
      "Heart disease deaths alone. The 2021 review pooled just two studies for this figure. The study of 91,891 US adults is one of them, and had found a 68% higher risk (range 50% to 87%).",
      "Overlap with single studies. The 2019 US study, which found no link, is one of the four studies behind the 2021 review’s figure for cardiovascular deaths, and so is an earlier paper from the Italian study.",
      "Two reviews, partly one source. The 2024 umbrella review in the BMJ takes its figure for heart disease deaths from the 2021 review quoted above. Its 50% figure for cardiovascular deaths comes from another review, and we could not check which studies are in that one.",
      "The quality ratings differ. One 2024 umbrella review rates the evidence on cardiovascular deaths as very low quality. The other finds moderate certainty for a different measure: about 5% more risk for each 50 g eaten a day.",
      "Dying of a disease is not the same as getting it. In the health workers, the quarter who ate the most had 1.05 times the rate of cardiovascular deaths (range 0.99 to 1.11), which could be chance. A study of overlapping groups of US health workers did find 11% more cardiovascular disease in those who ate the most.",
      "Diet as a whole. Among health workers with similar diet quality, ultra-processed food showed no consistent link with deaths. The Italian study found the opposite: the link with deaths was not explained by the poor quality of the food.",
    ],
    unknown: [
      "Whether the processing itself matters, or whether eating a lot of this food is mainly a sign of a poor diet. One of the umbrella reviews says this is unclear.",
      "Which foods matter most. In the health workers, ready-to-eat meat, poultry and seafood products showed the strongest links with deaths.",
      "What a trial that changed people’s diets for years would show. None of the papers quoted here is one.",
    ],
    records: ["Q7LJ63UJ", "QX65IGGZ", "QOKO6WAG"],
  },
  {
    slug: "moderate-drinking-live-longer", library: "moderate-drinking-health",
    question: "Do moderate drinkers live longer?",
    answer: "Studies disagree. A 2025 US National Academies report concluded, with moderate certainty, that moderate drinkers have lower death rates than people who never drink. But a 2023 review of 107 studies found no significant benefit, and genetic studies from China and the UK found no protection. Heavier drinking is linked to more deaths.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W4379742257", value: "918,529", what: "US adults followed for about 12.7 years. Light and moderate drinkers died less often than people who had never drunk." },
      { wid: "W2311763102", value: "RR = 0.86", what: "Risk of death in low-volume drinkers before correcting for unfair comparisons: 14% lower." },
      { wid: "W2311763102", value: "RR = 0.97", what: "The same risk after correcting for who counts as a non-drinker and for study quality: no longer a significant difference." },
      { wid: "W4362475462", value: "4 838 825", what: "People in the 107 studies of the 2023 review. Low or moderate daily drinking was not significantly linked to the risk of death." },
    ],
    asked: [
      { q: "Why do drinkers look healthier than non-drinkers in some studies?", a: "Partly because of who counts as a non-drinker. Some people stop drinking because they are ill, and counting them as non-drinkers makes drinkers look healthier than they are. In the 2016 review, the apparent benefit was no longer significant after correcting for this and for study quality." },
      { q: "Is there a safe amount of alcohol?", a: "A 2018 worldwide study, which weighed illness and injury as well as deaths, put the amount that minimises health loss at zero. Studies of deaths alone are more mixed. None of the papers quoted here is a trial, so where harm begins is not known exactly." },
      { q: "Is the risk the same for men and women?", a: "Not in the 2023 review: it found that risk rose at lower amounts for women than for men. The genetic evidence from China comes from men, because few women in that study drank." },
    ],
    discuss: [
      "Why might a group of “non-drinkers” include people who are already ill? How could that change the result?",
      "One study asked people how much they drink, and also used genes linked to drinking. What problem is that meant to solve?",
      "Two studies can use similar people and still reach different answers. Which choices by the researchers could explain that?",
      "What would you need to see before you said that light drinking helps, harms or does nothing?",
    ],
    sides: [
      { says: "Lower death rates in drinkers, mostly light or moderate ones", papers: [
        { wid: "W4379742257", quote: "Compared with lifetime abstainers, current infrequent, light, or moderate drinkers were at a lower risk of mortality from all causes" },
        { wid: "W7241582280", quote: "Compared with low alcohol consumption, moderate alcohol consumption was associated with lower all-cause and cardiovascular mortality, whereas never drinking was associated with lower all-cause, cardiovascular, and cancer mortality." },
        { wid: "W2109129984", quote: "Secondary analysis of mortality from all causes showed lower risk for drinkers compared with non-drinkers (relative risk 0.87 (0.83 to 0.92))." },
        { wid: "W2149650579", quote: "Low levels of alcohol intake (1-2 drinks per day for women and 2-4 drinks per day for men) are inversely associated with total mortality in both men and women." },
        { wid: "W2004808523", quote: "Persons with stable patterns of light and moderate alcohol intake had the lowest all-cause mortality." }] },
      { says: "No clear benefit, or a risk that starts low", papers: [
        { wid: "W4362475462", quote: "daily low or moderate alcohol intake was not significantly associated with all-cause mortality risk, while increased risk was evident at higher consumption levels, starting at lower levels for women than men" },
        { wid: "W2311763102", quote: "low-volume alcohol consumption has no net mortality benefit compared with lifetime abstention or occasional drinking" },
        { wid: "W4388871514", quote: "There was no genetic evidence of protection from moderate drinking for all-cause and cause-specific mortality, including CVD." },
        { wid: "W2889517514", quote: "We found that the risk of all-cause mortality, and of cancers specifically, rises with increasing levels of consumption, and the level of consumption that minimises health loss is zero." },
        { wid: "W7125738478", quote: "These findings do not support a protective interpretation of low-level alcohol consumption" }] },
      { says: "Heavier drinking: more deaths", papers: [
        { wid: "W2171583333", quote: "HRs comparing extreme drinkers (≥30 g/day in women and ≥60 g/day in men) to moderate drinkers (0.1-4.9 g/day) were 1.27 (95% CI 1.13 to 1.43) in women and 1.53 (1.39 to 1.68) in men." },
        { wid: "W4379742257", quote: "heavy drinkers had a significantly higher risk of mortality from all causes, cancer, and accidents (unintentional injuries)" }] },
    ],
    also: [
      { title: "Review of Evidence on Alcohol and Health", year: 2025, url: "https://doi.org/10.17226/28582", says: "The US National Academies concluded, with moderate certainty, that moderate drinkers have lower death rates from all causes than people who have never drunk. None of the report’s conclusions reached high certainty." },
      { title: "Alcohol consumption and the risk of all-cause and cause-specific mortality—a linear and nonlinear Mendelian randomization study", year: 2024, url: "https://doi.org/10.1093/ije/dyae046", says: "Among 278,093 UK adults, genes linked to drinking more went with more deaths, in a straight line. There was no sign of protection at modest amounts." },
      { title: "Why do only some cohort studies find health benefits from low volume alcohol use? A systematic review and meta-analysis of study characteristics that may bias mortality risk estimates", year: 2024, url: "https://doi.org/10.15288/jsad.23-00283", says: "A further analysis of the same 107 studies. Those with a fairer design found no lower risk in low-volume drinkers (relative risk 0.98). The others found a 16% lower risk." },
    ],
    differ: [
      "Who the non-drinkers are. Some people stop drinking because they are ill. If they are counted as non-drinkers, drinkers look healthier than they are. In the 2016 review, low-volume drinkers had a relative risk of 0.86 before correcting for this and for study quality, and 0.97, no longer significant, after it. The 2023 review is an update of that one, so the two are not separate evidence.",
      "Former drinkers may not be the whole explanation. The US study compared drinkers with people who had never drunk, and light and moderate drinkers still had lower death rates. But people who never drink may differ from drinkers in other ways.",
      "Which drinkers are compared. In the Swedish study of 81,598 people, both moderate drinkers and people who never drank had lower death rates than very light drinkers. In the Korean study of 1.1 million, light drinkers had higher death rates than occasional drinkers. The 2011 review’s figure of 0.87 is for all drinkers together, not moderate ones.",
      "What is added up. The 2018 worldwide study weighs illness and injury as well as deaths, which is a wider question than whether drinkers live longer.",
      "Other differences between people. The Chinese study looked at the same question in two ways. When it compared what people said they drank, moderate drinkers had the lowest death rates. When it used genes that affect how much men drink, the risk rose steadily with more alcohol.",
    ],
    unknown: [
      "Whether light drinking has any benefit of its own. None of the papers quoted here is a trial that assigned people to drink or not.",
      "Whether the genetic results hold in women and in other countries. Few women drank in the Chinese study. A [2024 study of UK adults](https://doi.org/10.1093/ije/dyae046) also found no protection.",
      "Where the risk starts to rise. The 2023 review found that it does so at lower amounts for women than for men.",
    ],
    records: ["QKTPWYOQ", "QUU5YDZB"],
  },
  {
    slug: "moderate-drinking-colorectal-cancer", library: "moderate-drinking-health",
    question: "Does moderate drinking raise the risk of colorectal cancer?",
    answer: "Heavy drinking is linked to more colorectal cancer. For light and moderate drinking, large studies disagree and the differences are small. A study of 23 million Koreans found a slightly higher risk, while an analysis pooling 16 studies found slightly lower odds at up to two drinks a day. A 2022 genetic study points to more risk with more alcohol.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2764196955", value: "23,323,730", what: "Korean adults followed for a median of 5.4 years. Even light drinking was linked to a higher risk of colorectal cancer." },
      { wid: "W2943631130", value: "0.92", what: "Odds ratio at up to two drinks a day, against people who drank very little or nothing: 8% lower odds." },
      { wid: "W2943631130", value: "1.25", what: "Odds ratio at more than three drinks a day: 25% higher odds." },
      { wid: "W4387972962", value: "139 cohort studies", what: "Studies in the 2023 review of several cancers; 106 were pooled. It linked light drinking to a higher risk of this cancer." },
    ],
    asked: [
      { q: "Does one drink a day raise the risk of bowel cancer?", a: "The large studies here do not agree. The Korean study links even one drink a day to a slightly higher risk. For mild to moderate drinking, it saw the rise in men and not in women. The analysis of 16 studies found slightly lower odds at up to two drinks a day. Both differences are small." },
      { q: "How much does heavy drinking raise it?", a: "In the analysis of 16 studies, more than three drinks a day went with 25% higher odds of colorectal cancer. Two to three drinks a day showed no clear difference." },
      { q: "Does the type of drink matter?", a: "It is not known. In one small Greek study, red wine went with lower odds, clearly in men but not in women. It asked 250 people who already had cancer about the past year, so memory may have affected the answers. A study of 1.28 million UK women found similar cancer trends in women who drank only wine and in other drinkers, though that was for cancers in general." },
    ],
    discuss: [
      "One study is very large and another is small with wide ranges. How should that change the weight you give each one?",
      "One kind of study starts with people who have cancer and looks back. Another follows people forward. What can go wrong in each?",
      "A 4% higher risk sounds small. What else would you need to know to judge what it means for one person?",
      "Which comparison group would you choose for a study of light drinking, and why?",
    ],
    sides: [
      { says: "Higher risk, even with light drinking", papers: [
        { wid: "W4387972962", quote: "Light alcohol consumption was significantly associated with higher risks of esophageal, colorectal, and breast cancers." },
        { wid: "W2764196955", quote: "Light drinking including even one alcoholic drink a day is associated with increased risks of esophageal, gastric and colorectal cancer." }] },
      { says: "Lower odds with light or moderate drinking, higher with heavy drinking", papers: [
        { wid: "W2943631130", quote: "light/moderate drinking (up to 2 drinks/day) was associated with a decreased risk of CRC (odds ratio [OR]: 0.92, 95% confidence interval [CI]: 0.88-0.98, p = 0.005), heavy drinking (2-3 drinks/day) was not significantly associated with CRC risk (OR: 1.11, 95% CI: 0.99-1.24, p = 0.08) and very heavy drinking (more than 3 drinks/day) was associated with a significant increased risk (OR: 1.25, 95% CI: 1.11-1.40, p < 0.001)" },
        { wid: "W4281260822", quote: "High alcohol consumption, and to a lower extent, also alcohol abstinence were associated with increased CRC risk." },
        { wid: "W2312990902", quote: "moderate alcohol intake (12-35 g/day) was associated with a significantly decreased likelihood of colorectal cancer in men (OR, 0.35; 95% CI, 0.16-0.74) and in women (OR, 0.40; 95% CI, 0.18-0.91). High alcohol intake (more than 48 g/day) was associated with an increased likelihood, which was significant in men (OR, 3.45; 95% CI, 1.35-8.83) but not in women (OR, 3.40; 95% CI, 0.50-22.92)." }] },
      { says: "Risk rises with the amount", papers: [
        { wid: "W4380562645", quote: "Moderate and heavy drinkers showed an increased risk of early-onset CRC compared with light drinkers (aHR, 1.09 [95% CI, 1.02 to 1.16] and aHR, 1.20 [95% CI, 1.11 to 1.29], respectively)." },
        { wid: "W2115500566", quote: "Increasing alcohol consumption was associated with increased risks of cancers of the oral cavity and pharynx (increase per 10 g/d = 29%, 95% CI = 14% to 45%, Ptrend < .001), esophagus (22%, 95% CI = 8% to 38%, Ptrend = .002), larynx (44%, 95% CI = 10% to 88%, Ptrend = .008), rectum (10%, 95% CI = 2% to 18%, Ptrend = .02)" }] },
    ],
    also: [
      { title: "Alcohol consumption, DNA methylation and colorectal cancer risk: Results from pooled cohort studies and Mendelian randomization analysis", year: 2022, url: "https://doi.org/10.1002/ijc.33945", says: "In a genetic analysis, a tendency to drink more went with higher odds of this cancer. The same paper pooled 32 cohort studies." },
      { title: "Association of alcohol intake over the lifetime with colorectal adenoma and colorectal cancer risk in the Prostate, Lung, Colorectal, and Ovarian Cancer Screening Trial", year: 2026, url: "https://doi.org/10.1002/cncr.70201", says: "Among 88,092 US adults, drinkers who averaged 14 or more drinks a week over their lives had 25% more of this cancer than those who averaged one or fewer. Those who averaged from 7 to under 14 had 21% less." },
      { title: "Review of Evidence on Alcohol and Health", year: 2025, url: "https://doi.org/10.17226/28582", says: "The US National Academies could not draw a conclusion about this cancer in moderate drinkers compared with people who have never drunk. Among moderate drinkers, it linked drinking more to a higher risk, with low certainty." },
    ],
    differ: [
      "The differences are mostly small. The review of 139 studies found a 4% higher risk with light drinking. The 23-million study found a 12% higher risk with mild to moderate drinking. That rise was seen in men (18%) and not in women. The analysis of 16 studies found 8% lower odds at up to two drinks a day.",
      "What drinkers were compared with. The 23-million study used non-drinkers. The analysis of 16 studies used people who drank nothing or very little (up to 1 g a day). The Greek study used people who drank less than 12 g a day, and the study of Koreans under 50 used light drinkers.",
      "Who the non-drinkers are. As general background, non-drinkers can include people who gave up because of illness, which can make light drinking look safer than it is.",
      "How the studies were done. The 23-million study recorded what people drank and then followed them. The Greek study asked 250 people who already had cancer, and 250 who did not, about the past year, and its authors warn that memory may have affected the answers. Its patients were also older: 63 on average, against 55.",
      "Size. The Greek study is small and its ranges are wide, so it counts for much less here than the analysis of 16 studies, which covers 14,276 people with the cancer.",
      "Colon or rectum. For the 1.28 million UK women, the abstract reports a rise in rectal cancer and does not mention colon cancer.",
      "The two Korean studies both use the country’s national health insurance data, so they are not fully separate evidence.",
    ],
    unknown: [
      "Whether light drinking lowers, raises or does not change the risk of this cancer.",
      "Whether the link is as strong in women as in men.",
      "Whether the type of drink matters. In the Greek study, red wine went with lower odds, clearly in men but not in women.",
      "What happens over a longer time. The 23-million study followed people for a median of 5.4 years, and cancers in general can take longer than that to appear.",
    ],
    records: ["QGJA62OO", "QZQNIE27"],
  },
  {
    slug: "saturated-fat-heart-disease", library: "diet-and-mortality",
    question: "Does saturated fat cause heart disease?",
    answer: "Reviews of trials disagree on whether eating less saturated fat prevents heart disease. A Cochrane review found 17% fewer heart and blood-vessel events of all kinds, but little or no effect on deaths. A 2025 review of 17 trials found little or no benefit over five years for people at low risk, and a possible benefit at high risk.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W1600958960", value: "17%", what: "Fewer cardiovascular events of all kinds with less saturated fat, in 12 trials with 53,758 people." },
      { wid: "W2097226936", value: "19%", what: "Fewer heart disease events when polyunsaturated fat replaced saturated fat, in eight trials with 13,614 people." },
      { wid: "W2340016801", value: "1.13", what: "Risk ratio for deaths from heart disease in the 2016 re-analysis, with a range from 0.83 to 1.54: no sign of a benefit." },
    ],
    asked: [
      { q: "Does cutting saturated fat help people live longer?", a: "The Cochrane review of trials found little or no effect on deaths. It did find fewer cardiovascular events of all kinds taken together. In a [2025 review](https://doi.org/10.7326/annals-25-02229), deaths from any cause were 4% lower, but that could be chance." },
      { q: "Does it matter what replaces it?", a: "Papers disagree. The American Heart Association paper says that swapping it for polyunsaturated oil lowered cardiovascular disease, and that swapping it for refined carbohydrates and sugars did not. The Cochrane review found no significant difference between polyunsaturated fat and carbohydrate. A [2025 review](https://doi.org/10.7326/annals-25-02229) found 25% fewer non-fatal heart attacks when polyunsaturated fat was the replacement." },
      { q: "Why do reviews of trials disagree?", a: "They count different trials and different things. A trial in Minnesota is in the 2010 review and the 2016 re-analysis, and was left out by the Cochrane review and the American Heart Association. Some count all cardiovascular events, others heart disease alone." },
    ],
    discuss: [
      "Why does it matter what people eat instead of saturated fat?",
      "One review counts all heart and blood-vessel events together; another looks at deaths. How can both be right?",
      "Old unpublished trial results were found and added later. What does that say about relying on published results alone?",
      "If you could pay for one new trial on this question, who would take part and what would you measure?",
    ],
    sides: [
      { says: "Less saturated fat, or replacing it, goes with less disease", papers: [
        { wid: "W1600958960", quote: "reducing dietary saturated fat reduced the risk of combined cardiovascular events by 17% (risk ratio (RR) 0.83; 95% confidence interval (CI) 0.70 to 0.98, 12 trials, 53,758 participants of whom 8% had a cardiovascular event, I² = 67%, GRADE moderate-quality evidence)" },
        { wid: "W2097226936", quote: "These findings provide evidence that consuming PUFA in place of SFA reduces CHD events in RCTs." },
        { wid: "W2625336870", quote: "randomized controlled trials that lowered intake of dietary saturated fat and replaced it with polyunsaturated vegetable oil reduced CVD by ≈30%, similar to the reduction achieved by statin treatment" },
        { wid: "W2553787900", quote: "Higher dietary intakes of major SFAs are associated with an increased risk of coronary heart disease." }] },
      { says: "No clear link or benefit", papers: [
        { wid: "W2340016801", quote: "these cholesterol lowering interventions showed no evidence of benefit on mortality from coronary heart disease (1.13, 0.83 to 1.54) or all cause mortality (1.07, 0.90 to 1.27)" },
        { wid: "W2112728975", quote: "a dietary intervention that reduced total fat intake and increased intakes of vegetables, fruits, and grains did not significantly reduce the risk of CHD, stroke, or CVD in postmenopausal women" },
        { wid: "W2151604950", quote: "Saturated fats are not associated with all cause mortality, CVD, CHD, ischemic stroke, or type 2 diabetes, but the evidence is heterogeneous with methodological limitations." },
        { wid: "W3036732773", quote: "Most recent meta-analyses of randomized trials and observational studies found no beneficial effects of reducing SFA intake on cardiovascular disease (CVD) and total mortality, and instead found protective effects against stroke." }] },
    ],
    also: [
      { title: "Effect of Interventions Aimed at Reducing or Modifying Saturated Fat Intake on Cholesterol, Mortality, and Major Cardiovascular Events: A Risk Stratified Systematic Review of Randomized Trials", year: 2025, url: "https://doi.org/10.7326/annals-25-02229", says: "A review of 17 trials with 66,337 people. Over five years it found little or no benefit for people at low cardiovascular risk, and possibly important benefits for people at high risk." },
      { title: "Saturated Fat Restriction for Cardiovascular Disease Prevention: A Systematic Review and Meta-analysis of Randomized Controlled Trials", year: 2025, url: "https://doi.org/10.31662/jmaj.2024-0324", says: "A review of nine trials with 13,532 people found no significant drop in heart attacks, coronary events or deaths. Its authors say that cutting saturated fat cannot be recommended for prevention at present." },
      { wid: "W2108791220", says: "In a trial of 458 men with a recent coronary event, more of those who swapped saturated fat for safflower oil died. Some of its data were missing from earlier reviews and were recovered decades later." },
      { wid: "W2127287605", says: "In 13 studies that followed 310,602 people, those who ate the most linoleic acid, a polyunsaturated fat, had 15% fewer heart disease events than those who ate the least." },
    ],
    differ: [
      "What was counted. The Cochrane review’s 17% is for all cardiovascular events together. For deaths from heart disease and for non-fatal heart attacks it found little or no effect, and for heart disease events overall it called the evidence unclear.",
      "Heart disease alone. A 2010 review of eight trials found 19% fewer heart disease events when polyunsaturated fat replaced saturated fat, and 20% fewer deaths from heart disease. The 2016 re-analysis, with a different set of trials, looked at deaths from heart disease and found no clear drop.",
      "Which trials count. The 2016 re-analysis pooled five trials with 10,808 people, including [one in Minnesota](W2154366826) whose unpublished data were partly recovered decades later. The American Heart Association left Minnesota out of the four trials behind its 30%. The Cochrane review left it out too, because people were followed for about a year on average. The 2010 review included it.",
      "Trials in more than one review. Some trials appear in more than one of the reviews quoted here, so the reviews are not separate evidence. The 2006 trial of 48,835 women, which found no significant drop, is the largest trial inside the Cochrane review.",
      "What people eat instead. The American Heart Association paper says that swapping saturated fat for refined carbohydrates and sugars did not lower cardiovascular disease, while swapping it for polyunsaturated oil did. The Cochrane review found no significant difference between swapping it for polyunsaturated fat and swapping it for carbohydrate.",
      "How much the diet changed. In the 2006 trial of 48,835 women, saturated fat fell by only 2.9% of energy. The Cochrane review found that bigger cuts went with bigger benefits.",
      "What the 2020 review says about stroke. Its “protective effects against stroke” appears to be about saturated fat itself, not about cutting it. The 2015 review found no link with ischaemic stroke, the kind caused by a blocked blood vessel, and the Cochrane review called the effect of cutting saturated fat on stroke unclear.",
      "Studies that only watch what people eat are weaker evidence than trials, and they disagree less than it seems. One review’s estimate for heart disease (1.06, range 0.95 to 1.17) overlaps with the estimate from two US groups (1.18, range 1.09 to 1.28). The two may share some of the same people.",
    ],
    unknown: [
      "Whether eating less saturated fat helps people live longer. The Cochrane review found little or no effect on deaths. (It is dated 2015 here, but its abstract describes searches up to October 2019, so it is a later update.)",
      "Which older trials should count. The authors of the 2016 re-analysis say unpublished results have made the benefit look larger than it is.",
      "Whether the food matters more than the fat. The 2020 review argues that whole-fat dairy, unprocessed meat and dark chocolate are not linked to more cardiovascular disease.",
    ],
    records: ["QB7MKWLZ", "Q72467Z3"],
  },
  {
    slug: "is-ego-depletion-real", library: "ego-depletion",
    question: "Is ego depletion real?",
    answer: "Ego depletion, the idea that self-control weakens after use, looks tiny or absent with the short tasks most studies use. Three projects run in many labs found effects of 0.04, 0.10 and 0.06. A 2025 project with a harder task of 30 to 40 minutes found 0.31 to 0.35, and our library holds no separate repeat.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2499154041", value: "d = 0.04", what: "Effect in the 2016 project: 23 labs, 2,141 people. The range included zero." },
      { wid: "W3014898655", value: "d = 0.10", what: "Effect in the 2020 project: 12 labs, 1,775 people. Small, and statistically significant." },
      { wid: "W3119325546", value: "d = 0.06", what: "Effect in the 2021 project: 36 labs, 3,531 people, about 30% of them left out under rules set in advance. Not significant. With everyone included it was 0.08, which was significant." },
      { wid: "W4415250348", value: "d = 0.31 to 0.35", what: "Effect in the 2025 project: 2,078 people and a demanding task of 30 to 40 minutes." },
    ],
    asked: [
      { q: "What is ego depletion?", a: "The idea that self-control gets weaker after you use it, so that one hard task leaves less for the next. Most studies test it with a tiring task followed by a second task that needs self-control." },
      { q: "Why did older studies find a larger effect?", a: "Studies that find nothing are published less often. A 2010 review found an average effect of 0.62. A 2014 re-analysis of its data corrected for this and could not tell the effect from zero." },
      { q: "Does a longer task make a difference?", a: "Perhaps. The 2025 project used 30 to 40 minutes and found a clear effect. But a 2023 study of 180 people found weaker grip endurance after a 10-minute task and not after 5 or 20 minutes, so longer does not simply mean more." },
    ],
    discuss: [
      "Early papers reported an effect, and three later projects in many laboratories found little or none, and a fourth, with a longer task, found one. What could explain this?",
      "What does it mean to fix a plan before looking at the data, and why might it change the result?",
      "The effect may depend on how long the tiring task is. How would you test that fairly?",
      "When two supporters of a theory defend it, what should you look for in their argument?",
    ],
    sides: [
      { says: "Little or no effect", papers: [
        { wid: "W3119325546", quote: "Confirmatory tests found a nonsignificant result ( d = 0.06)." },
        { wid: "W2499154041", quote: "the size of the ego-depletion effect was small with 95% confidence intervals (CIs) that encompassed zero (d = 0.04, 95% CI [-0.07, 0.15]" },
        { wid: "W2787361202", quote: "Although we used a large sample of more than 2000 participants for our analyses, we did not find any significant evidence of ego depletion" },
        { wid: "W2186516452", quote: "We find very little evidence that the depletion effect is a real phenomenon, at least when assessed with the methods most frequently used in the laboratory." },
        { wid: "W2007393966", quote: "we found very strong signals of publication bias, along with an indication that the depletion effect is actually no different from zero" }] },
      { says: "There is an effect", papers: [
        { wid: "W4415250348", quote: "Results consistently demonstrated significant ego depletion effects (d = 0.31 to 0.35) with minimal heterogeneity (I 2 = 0)." },
        { wid: "W3014898655", quote: "Data from 12 labs across the globe (N = 1,775) revealed a small and significant ego depletion effect, d = 0.10." },
        { wid: "W2060763381", quote: "Results revealed a significant effect of ego depletion on self-control task performance." },
        { wid: "W2529112977", quote: "Despite these serious problems, the Carter et al. (2015) meta-analysis results actually indicate that there is a real depletion effect - contrary to their title." }] },
      { says: "Longer tasks, with mixed results", papers: [
        { wid: "W2921388073", quote: "A significant ego-depletion effect was found in Study 1 (greater interference effect and accuracy decline in high inhibition demands than in control condition) but not in Study 2." },
        { wid: "W4377292348", quote: "In the handgrip task, endurance performance was worse following incongruent word Stroop than congruent word Stroop for 10-min tasks but not 5-min and 20-min tasks." }] },
    ],
    also: [
      { wid: "W2000625275", says: "Four experiments in 2014 used a common way of tiring people’s self-control. None found a clear effect." },
      { wid: "W2751243320", says: "A 2017 experiment with its plan registered in advance did find an effect, after a colour-naming test (the Stroop task)." },
      { wid: "W2580798662", says: "A 2017 re-analysis of the 23-lab project agreed with it: the data speak against a medium or small effect." },
      { wid: "W4411356972", says: "A 2025 review of studies in athletes found somewhat worse sports performance after a tiring mental task (SMD = -0.38), and warned that studies finding nothing may be missing." },
    ],
    differ: [
      "How hard and how long the tiring task is. In the 23-lab project of 2016 it took seven and a half minutes. In the 2025 project a demanding task took 30 to 40 minutes, and its authors argue that a more intense task is needed to see the effect.",
      "Unpublished results. Studies that find nothing are published less often. The 2014 paper re-analysed the data of the 2010 review, which had an average effect of 0.62. After correcting for this, it could not tell the effect from zero. That is why the 2010 review counts for less here.",
      "How the older studies are read. The 2015 set of meta-analyses found very little evidence. Two supporters of the theory replied in 2016 that it left out many of the best studies and that its own numbers show an effect. One of them, Roy Baumeister, is a leading author of the theory.",
      "Plans fixed in advance. The projects of 2016, 2020 and 2021 registered their plans before analysing the data, which leaves less room for chance findings. The abstract of the 2025 project does not say whether it did.",
      "Who did the work. The 2020 and 2025 projects, and the [2017 experiment](W2751243320), which all found an effect, have the same lead author. The 2014 and 2015 papers, which found little or none, share two authors. Neither group is fully independent.",
      "Different tasks. The projects used different ways of tiring people’s self-control and of measuring it afterwards.",
    ],
    unknown: [
      "Whether the larger effect of long tasks holds up. The 2025 result points that way, but an earlier paper that used one hour of tiring work found an effect in one experiment (82 people) and not in the other (52 people). A 2023 study of 180 people found weaker grip endurance after a 10-minute task but not after 5 or 20 minutes, so longer does not simply mean more.",
      "Whether it depends on how tired people feel. The 36-lab project saw a larger effect in people who reported more fatigue, but that was an exploratory result.",
    ],
    records: ["QZ6XTO7L", "QGESHM3J"],
  },
  {
    slug: "is-willpower-a-limited-resource", library: "ego-depletion",
    question: "Is willpower a limited resource?",
    answer: "The evidence that willpower is a supply that runs out is weak and disputed. Early papers proposed one, but three large projects run in many labs found little or no drop in self-control after a short tiring task. A 2025 project found a drop after a long one, but tiring is not proof that a supply ran out.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2499154041", value: "d = 0.04", what: "Drop in self-control after a short tiring task in the 2016 project: 23 labs, 2,141 people. The range included zero." },
      { wid: "W3014898655", value: "d = 0.10", what: "The same kind of test in 2020: 12 labs, 1,775 people. Small, and statistically significant." },
      { wid: "W3119325546", value: "d = 0.06", what: "The same kind of test in 2021: 36 labs, 3,531 people, about 30% of them left out under rules set in advance. Not significant. With everyone included it was 0.08, which was significant." },
      { wid: "W4415250348", value: "d = 0.31 to 0.35", what: "The 2025 project: 2,078 people and a demanding task of 30 to 40 minutes." },
    ],
    asked: [
      { q: "Does sugar restore willpower?", a: "Papers disagree. A 2007 paper reported that self-control uses up blood glucose and that a glucose drink undid the effect of a tiring task. In a 2014 experiment with 70 people, a sugary drink did not." },
      { q: "Does it matter whether you believe willpower is limited?", a: "Studies disagree. Experiments published in 2010 found that people who saw self-control as not limited showed no drop after a tiring task. A 2023 repeat of one of them with 187 people did not find this, and nor did the project in 36 labs." },
      { q: "If it is not a supply, why does self-control slip?", a: "One proposal, from a 2011 paper, is that the brain has enough resources and spends them on what matters most to the person. That is an argument with predictions to test, not a finished answer." },
    ],
    discuss: [
      "What is the difference between “self-control gets worse after use” and “a supply has run out”?",
      "What evidence would show that willpower is a real supply, and not a change in motivation or attention?",
      "One explanation is about what people believe. How could an experiment separate belief from tiredness?",
      "Which paper here would you trust most, and what would change your mind?",
    ],
    sides: [
      { says: "Self-control uses up a limited supply", papers: [
        { wid: "W3124686", quote: "A program of laboratory studies suggests that self-control depends on a limited resource, akin to energy or strength." },
        { wid: "W2146569853", quote: "A single act of self-control causes glucose to drop below optimal levels, thereby impairing subsequent attempts at self-control." },
        { wid: "W4402300076", quote: "Recent challenges offered alternative explanations (which have largely failed) and questioned replicability (which has now been well established)." },
        { wid: "W2529112977", quote: "Despite these serious problems, the Carter et al. (2015) meta-analysis results actually indicate that there is a real depletion effect - contrary to their title." }] },
      { says: "It is not a supply that runs out", papers: [
        { wid: "W2186516452", quote: "Our results strongly challenge the idea that self-control functions as if it relies on a limited psychological or physical resource." },
        { wid: "W2152858830", quote: "the brain has both sufficient resources and resource delivery mechanisms with which to support self-control but that these resources are allocated in accordance with personal priorities" },
        { wid: "W2134461388", quote: "Results suggest that sugar consumption does not counteract ego depletion even when dissimilar self-control tasks are used." }] },
      { says: "Does self-control drop after use at all?", papers: [
        { wid: "W3119325546", quote: "Hence, preregistered analyses did not find evidence for a depletion effect." },
        { wid: "W2499154041", quote: "the size of the ego-depletion effect was small with 95% confidence intervals (CIs) that encompassed zero (d = 0.04, 95% CI [-0.07, 0.15]" },
        { wid: "W3014898655", quote: "Data from 12 labs across the globe (N = 1,775) revealed a small and significant ego depletion effect, d = 0.10." },
        { wid: "W4415250348", quote: "Results consistently demonstrated significant ego depletion effects (d = 0.31 to 0.35) with minimal heterogeneity (I 2 = 0)." }] },
      { says: "Is it about what people believe?", papers: [
        { wid: "W2118108696", quote: "People who viewed the capacity for self-control as not limited did not show diminished self-control after a depleting experience." },
        { wid: "W4382601574", quote: "our results cast doubts on the claim that an individual's view of whether willpower is limited or not affects one's susceptibility to the ego-depletion effect" }] },
    ],
    also: [
      { wid: "W2060763381", says: "A 2010 review pooled 83 studies and found a drop in self-control after a tiring task." },
      { wid: "W2007393966", says: "A 2014 paper re-analysed that review, which had found a medium-sized drop (d = 0.62). It found strong signs that studies finding nothing were missing, and a hint that the true drop is no different from zero." },
      { wid: "W4249588751", says: "A 2021 experiment with its plan fixed in advance set two theories against each other. Blood pressure showed no sign that people stop trying after a hard task, which one rival of the supply idea predicts. It also found moderate evidence of a drop in self-control, and an unexpected result limited what it could say about the two theories." },
    ],
    differ: [
      "Two questions get mixed up: whether self-control drops after use, and why. Even a clear drop could mean that people run out, or that they choose to spend less effort.",
      "Different kinds of paper. The glucose paper of 2007 reports experiments. The 2011 reply is an argument from evolution and physiology, with new predictions to test. All four papers quoted for the limited supply (2002, 2007, 2016 and 2024) share an author, Roy Baumeister, who defends the theory, so they are not independent voices.",
      "Size and planning. The projects of 2016 (23 labs, 2,141 people), 2020 (12 labs, 1,775 people) and 2021 (36 labs, 3,531 people) set out their methods in advance, so they count for more here than single small studies.",
      "Length of the tiring task. The project of 2016 used seven and a half minutes; the 2025 one used 30 to 40 minutes.",
    ],
    unknown: [
      "What a supply would physically be. Glucose is one suggestion, and it is disputed. In a small 2014 experiment (70 people), a sugary drink did not undo the effect of a tiring task.",
      "Whether beliefs about willpower matter. The 2010 studies found that they do. A 2023 repeat of one of them with 187 people did not find it, and nor did the 36-lab project.",
      "Whether the drop after long tasks will be found again by others.",
    ],
    records: ["QJA63EJ5", "QNJTRP42", "QS3UCEIJ", "Q4QNZ3VV"],
  },
  {
    slug: "does-growth-mindset-work", library: "growth-mindset",
    question: "Does growth mindset work?",
    answer: "Growth mindset lessons raise school grades very little, if at all, on average. A 2022 review of 63 studies found a tiny effect, no longer significant after correcting for possible unpublished results. A rival review found a small gain in the groups expected to benefit most. Large trials disagree too: gains for lower-achieving US students, none in Argentina or Indonesia.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W4308060187", value: "0.05", what: "Average effect on achievement across 63 studies with 97,672 students. Not significant after correcting for possible unpublished results." },
      { wid: "W4308060187", value: "0.02", what: "The same effect in the six highest-quality studies: not significant." },
      { wid: "W4282843755", value: "2.81 grade percentage points", what: "Gain for struggling students in a US trial where teachers gave the lessons: 1,996 students, 50 teachers." },
      { wid: "W4410037146", value: "−0.01 to +0.065", what: "Range of effects in the strongest of 24 randomised trials: none to very small." },
    ],
    asked: [
      { q: "Who gains from growth mindset lessons?", a: "Lower-achieving students, in some US trials. A national trial found better grades for them, and a 2022 trial found 2.8 percentage points for struggling students. The 2022 review, though, found that no factor suggested by the theory made a significant difference." },
      { q: "Why do studies of growth mindset disagree?", a: "Quality and authorship may explain part of it. In the 2022 review, the six highest-quality studies together showed no significant effect, and authors with a financial interest in good results reported larger effects. Defenders of the theory reply that effects differ between people and settings. A [2023 commentary](https://doi.org/10.1037/bul0000384) says that the way the 2022 review pooled its studies hid gains in at-risk students." },
      { q: "Has it worked outside the United States?", a: "Results are mixed. Large programmes in Argentina and Indonesia did not raise achievement or exam scores. A trial with 1,766 Chinese primary school students reported some protection against falling achievement three months later." },
    ],
    discuss: [
      "The average effect is small, but some groups may gain more. When is it fair to report a result for one group only?",
      "Some studies were written by people who could gain from good results. How should readers take that into account?",
      "Why might the same short lesson work in one school and not in another?",
      "A school has limited time and money. What would you want to know before it chose this programme?",
    ],
    sides: [
      { says: "Little or no effect on achievement", papers: [
        { wid: "W4308060187", quote: "We conclude that apparent effects of growth mindset interventions on academic achievement are likely attributable to inadequate study design, reporting flaws, and bias." },
        { wid: "W4410037146", quote: "growth mindset interventions targeted for school‐age students, do not have much or any relevant impact in academic achievement" },
        { wid: "W3045095368", quote: "neither version of the intervention raised students’ national exam scores or aspirations for higher education levels weeks after it ended" },
        { wid: "W3044669906", quote: "Yet, I find no evidence that it affected students’ propensity to find tasks less intimidating, school climate, school performance, achievement, or post-secondary plans." }] },
      { says: "A gain for some students", papers: [
        { wid: "W2964722401", quote: "improved grades among lower-achieving students and increased overall enrolment to advanced mathematics courses in a nationally representative sample of students in secondary education in the United States" },
        { wid: "W4282843755", quote: "The intervention improved the grades of struggling students in the target class by 0.27 standard deviations, or 2.81 grade percentage points." },
        { wid: "W4380302581", quote: "The intervention also substantially improved student achievement in socioeconomically disadvantaged classes, reducing inequality in educational outcomes." },
        { wid: "W4387563413", quote: "the growth mindset intervention to some extent protected students' academic achievement from a downward trajectory at follow-up" },
        { wid: "W2789363920", quote: "Overall effects were weak for both meta-analyses. However, some results supported specific tenets of the theory, namely, that students with low socioeconomic status or who are academically at risk might benefit from mind-set interventions." }] },
      { says: "Two of the theory’s researchers defend it", papers: [
        { wid: "W3116178148", quote: "large-scale studies, including preregistered replications and studies conducted by third parties (such as international governmental agencies), justify confidence in growth mindset research" }] },
      { says: "A broad benefit, on weaker evidence", papers: [
        { wid: "W4392863705", quote: "provide evidence of the positive impact of growth mindset interventions on students' academic achievement, motivation, engagement, resilience, and persistence" }] },
    ],
    also: [
      { title: "A systematic review and meta-analysis of growth mindset interventions: For whom, how, and why might such interventions work?", year: 2023, url: "https://doi.org/10.1037/bul0000368", says: "This review of 53 groups of people came out in the same journal as the 2022 review. It found a small gain in achievement (d = 0.14) in groups expected to benefit most, where lessons were delivered as planned." },
      { title: "Why meta-analyses of growth mindset and other interventions should follow best practices for examining heterogeneity: Commentary on Macnamara and Burgoyne (2023) and Burnette et al. (2023).", year: 2023, url: "https://doi.org/10.1037/bul0000384", says: "A commentary on the two reviews. Using the 2023 review’s methods on the 2022 review’s data, it did find an effect in at-risk students." },
      { wid: "W2793065899", says: "In a trial with 7,686 new students at a US university, lessons raised the grades of Latino students by about 0.4 of a grade point." },
      { wid: "W3048936667", says: "A trial at another university found no difference in grades or in how many students stayed on." },
    ],
    differ: [
      "Who is counted. The US national trial set out in advance to look at lower-achieving students. An average over all students can hide a gain in one group.",
      "The quality of the studies. In the 2022 review, the six highest-quality studies together showed no significant effect. In the 2025 review of 24 randomised trials, the strongest ones found effects between −0.01 and +0.065.",
      "Who ran them. The 2022 review found larger effects in studies by authors with a financial interest in good results.",
      "What the trials did. The US national trial was a short online lesson, and grades changed where classmates’ norms fitted its message. In the 2022 US trial teachers gave the lessons. The 2023 trial (319 teachers, 11,560 students) did not teach the students at all: it encouraged teachers to support growth-mindset ideas in class.",
      "The programmes in Argentina and Indonesia. In Argentina, students read, wrote a letter to a classmate and posted it in class. The programme in Indonesia also taught students to manage their feelings and behaviour.",
      "Who is speaking. The 2020 paper that defends the research is by David Yeager and Carol Dweck, who are also authors of the US national trial. Yeager is an author of the 2023 trial too. The paper argues that effects differ between people and settings. On the other side, the 2018 meta-analyses and the critical 2022 review share two authors.",
      "Kinds of evidence. The 2024 paper is a qualitative review of documents, not a trial or a pooled analysis, so it counts for little here.",
    ],
    unknown: [
      "Who gains, and how reliably. The US trials of 2019 and 2022 found gains in lower-achieving or struggling students, the 2023 trial found them in disadvantaged classes, and the 2018 meta-analyses point the same way.",
      "Whether some students gain more than others. The 2022 review found that no factor suggested by the theory made a significant difference, and the trial in Argentina saw little sign that any group did better. In Indonesia the effects on study habits and social skills were stronger for disadvantaged students, though exam scores overall did not rise.",
      "Which settings help. The US results suggest that the setting matters, but not in a simple way. In the 2022 trial, gains were largest for students whose teachers had believed, before the lessons, that ability is fixed.",
      "Whether other things change. In Indonesia, some study habits and social skills shifted, but that was measured only weeks after the programme ended.",
    ],
    records: ["QJ7YKC5O"],
  },
  {
    slug: "social-media-teen-mental-health", library: "social-media-teen-mental-health",
    question: "Does social media cause mental health problems in teens?",
    answer: "Social media has not been shown to cause mental health problems in teens. Large reviews mostly find a very small link with symptoms such as anxiety and depression, though some find a clearer one, above all in girls. A link does not show which causes which, and experiments that cut use disagree.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W7221031988", value: "r = .08", what: "Link between social media use and depression in 12 studies, where 1 would be a perfect match. For anxiety it was 0.093, in five studies." },
      { wid: "W4399969066", value: "1 094 890 adolescents", what: "Young people in the 143 studies of a 2024 review. Among those with mental health conditions, the link with time spent was 0.08." },
      { wid: "W4224326984", value: "OR = 1.72", what: "Odds of depression symptoms in girls with more time on social media: 72% higher. In boys the figure was 1.20, or 20% higher." },
      { wid: "W7238754392", value: "close to 95%", what: "Young adults who did not keep to their social media limits in the last study of a 2026 paper, which found no benefit from limits." },
    ],
    asked: [
      { q: "Does cutting down on social media improve mental health?", a: "Experiments disagree. Two that set daily limits saw depression fall more in the group that cut use over three weeks. A 2026 paper with four studies of young adults found no benefit, and many people did not keep to the limits. A Danish study of 1,095 people found better well-being after a week without Facebook. Most of these tested undergraduates or adults, not younger teens." },
      { q: "Are girls more affected than boys?", a: "Some papers suggest so. One 2022 review found a stronger link with depression symptoms in girls than in boys, and a 2022 re-analysis points the same way. A study of 25,629 pupils in Greater Manchester found no link over time in either." },
      { q: "Which comes first, the use or feeling worse?", a: "It is not settled. A study of 11,876 US children found that a rise in a child’s own use came before slightly more depressive symptoms, and that depressive symptoms did not come before more use. The Greater Manchester study found no link from use to later symptoms." },
    ],
    discuss: [
      "If teens who use social media more feel worse, which explanations are possible? List at least three.",
      "Some experiments asked people to cut their use. Who took part, and can the results be applied to younger teens?",
      "What counts as “using social media”? How could the definition change the result?",
      "Two groups of researchers read the same experiments differently. What would you check first?",
    ],
    sides: [
      { says: "A link with worse mental health, from very small to moderate", papers: [
        { wid: "W7221031988", quote: "Twelve studies examined depression outcomes (pooled r = .08, 95% CIs [0.04, 0.11]), and five studies examined anxiety (pooled r = 0.093, 95% CIs [0.059, 0.126]), showing very small linear effects." },
        { wid: "W4399969066", quote: "In these samples, a positive and significant meta-correlation was found between social media use and internalizing symptoms, both for time spent (n = 2893; r, 0.08; 95% CI, 0.01 to 0.15; P = .03; I2, 57.83)" },
        { wid: "W4224326984", quote: "Overall, more TSSM was significantly associated with a higher risk of depression symptoms (OR = 1.60, 95%CI: 1.45 to 1.75) with high heterogeneity" },
        { wid: "W4210719381", quote: "among girls, there is a consistent and substantial association between mental health and social media use (median betas from -0.11 to -0.24)" },
        { wid: "W4410551898", quote: "reporting higher than person-level mean social media use in years 1 and 2 after baseline was associated with greater depressive symptoms in the subsequent year" },
        { wid: "W7225428345", quote: "Social media use was significantly associated with worse mental health (r = 0.308, 95%CI: 0.239–0.374, p < 0.001) with high heterogeneity" }] },
      { says: "No link, or weak and inconsistent evidence", papers: [
        { wid: "W4403099543", quote: "Results indicated that the current pool of research is unable to support claims of harmful effects for social media use on youth internalizing disorders." },
        { wid: "W7123791431", quote: "There was no evidence that time spent on social media or gaming frequency predicted later internalizing symptoms among girls or boys." },
        { wid: "W3195706482", quote: "Results showed that most reviews interpreted the associations between social media use and mental health as 'weak' or 'inconsistent,' whereas a few qualified the same associations as 'substantial' and 'deleterious.'" }] },
      { says: "Experiments that cut use", papers: [
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2899535553", quote: "The limited use group showed significant reductions in loneliness and depression over three weeks compared to the control group." },
        { wid: "W2549950368", quote: "taking a break from Facebook has positive effects on the two dimensions of well-being: our life satisfaction increases and our emotions become more positive" },
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" }] },
      { says: "A dispute about the experiments", papers: [
        { wid: "W4409639536", quote: "We argue that this conclusion is invalid due to a fundamental conceptual flaw: the review blends together methods, durations, and outcomes in ways that render the resulting findings uninterpretable while also omitting key results." }] },
    ],
    also: [
      { wid: "W4415564539", says: "A 2025 review of 24 studies of teenagers and young adults found a clearer link, 0.22 on a scale where 1 is a perfect match. Its studies vary a great deal." },
      { title: "The effects of social media abstinence on affective well-being and life satisfaction: a systematic review and meta-analysis", year: 2025, url: "https://doi.org/10.1038/s41598-025-90984-3", says: "Ten studies of stopping social media, with 4,674 people. On average there was no significant change in good mood, bad mood or life satisfaction, and the length of the break made no clear difference." },
      { title: "Reducing Social Media Use Decreases Depression Symptoms: A Meta-Analysis of Randomised Controlled Trials", year: 2025, url: "https://doi.org/10.3390/ejihpe15110222", says: "Ten trials with 1,491 people. Those who cut down or stopped had slightly fewer symptoms of depression (g = 0.25)." },
      { title: "The Effect of Deactivating Facebook and Instagram on Users’ Emotional State", year: 2025, url: "https://doi.org/10.3386/w33697", says: "Two large US experiments before the 2020 election. Six weeks without Facebook improved an index of happiness, depression and anxiety by 0.06 of a standard deviation. For Instagram it was 0.04. Both are very small." },
      { title: "Do social media experiments prove a link with mental health: A methodological and meta-analytic review.", year: 2025, url: "https://doi.org/10.1037/ppm0000541", says: "This review of experiments found an average effect that could not be told apart from zero, with large differences between studies." },
    ],
    differ: [
      "How the studies were done. The 2026 review of 37 studies kept studies that followed young people over time, plus one experiment. Its figures come from 12 studies of depression and five of anxiety, and are about 0.08 to 0.09 on a scale where 1 is a perfect match.",
      "Who was studied. In the 2024 review of 143 studies, the link of 0.08 (1 would be a perfect match) is for young people with mental health conditions, and the review says the general population looks much the same.",
      "Why one review counts for less. The 2026 review of 12 studies found a link of 0.308, where 1 would be a perfect match. Its studies vary a great deal, and its abstract does not say that they followed young people over time, so we give it less weight.",
      "Even large studies that followed children over time disagree. One of 11,876 US children found that a rise in a child’s own use came before slightly more depressive symptoms. One of 25,629 pupils in Greater Manchester found no such pattern.",
      "What is counted as use. The 2022 paper re-analysed data from which others had reported a tiny link. Looking at social media alone, and at girls alone, it found a larger one.",
      "Who took part in the experiments. The one that found lower depression and anxiety tested 220 people aged 17 to 25 who were already distressed. In the 2018 study of 143 undergraduates, depression fell more in the group that cut use, but anxiety fell in both groups. The Danish study of 1,095 people measured well-being after one week without Facebook, not illness.",
      "Whether people kept to the limits. The 2026 paper, with four studies of young adults, found no benefit from limiting social media. Many people did not keep to the limits: in its last study, close to 95% did not.",
      "How experiments are pooled. The commentary quoted here disputes [a review by Christopher Ferguson](https://doi.org/10.1037/ppm0000541), which concluded that experiments undermine the claim that cutting social media time would improve mental health. That review is not in our library. Ferguson also led the review of 46 studies quoted above, which is a different paper. Jonathan Haidt, one of the two authors of the commentary, also co-wrote the 2022 re-analysis quoted above.",
    ],
    unknown: [
      "Which way it runs: whether use harms mental health, whether young people who feel worse use it more, or both.",
      "What cutting use would do for younger teenagers. Three of the experiments quoted here tested undergraduates, young adults or people aged 17 to 25. The abstract of the Danish one gives no ages.",
      "Who is most affected. One review found a stronger link with depression in girls than in boys, and the 2022 re-analysis points the same way. The Greater Manchester study found no link in either.",
    ],
    records: ["QZXX5YSU"],
  },
  {
    slug: "screen-time-anxiety-teens", library: "social-media-teen-mental-health",
    question: "Does screen time cause anxiety in teens?",
    answer: "Screen time has not been shown to cause anxiety in teens. Young people with more screen time do report more anxiety, but most of that evidence measures both at the same moment. Studies that follow young people over time find a small link or none, and the trials we quote mostly tested young adults.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W7214684264", value: "OR 1.40", what: "Odds of anxiety with more screen time, pooled from 17 studies of ages 6 to 19: 40% higher. Mostly measured at one moment." },
      { wid: "W3139313496", value: "Thirty-five studies", what: "Studies over time in a 2021 review. It found a small link with later depression, and not enough evidence of one with anxiety." },
      { wid: "W4409709971", value: "4058 adolescents", what: "Australian teenagers. Screen time and anxiety went together when measured at the same time, and not a year later." },
    ],
    asked: [
      { q: "How many hours of screen time are too many?", a: "The papers here do not give a limit. The 2026 review saw the odds of anxiety rise gradually with more screen time, with no clear cut-off. Two other papers report links above about one hour, or from three to four hours a day. These are links, not safe limits." },
      { q: "Could anxiety lead to more screen time?", a: "It could. The authors of the Australian study suggest the link may run both ways. For depression, a 2021 review found little evidence of this. In a Norwegian study of 23,790 teenagers, a large part of the link between screens and mental health seemed to come from shared genetic risk." },
      { q: "Would cutting screen time lower anxiety?", a: "For teenagers this is not known. In distressed people aged 17 to 25, limiting social media lowered anxiety more than in a comparison group. In undergraduates, anxiety fell in both groups." },
    ],
    discuss: [
      "Why is measuring screen time and anxiety at the same moment weaker than following people over time?",
      "People often misjudge their own screen time. How could that affect a study?",
      "Which other things in a teenager’s life could raise both screen time and anxiety?",
      "Plan a fair test of cutting screen time in your age group. What would you measure, and for how long?",
    ],
    sides: [
      { says: "More screen time goes with more anxiety", papers: [
        { wid: "W7214684264", quote: "Greater screen exposure was associated with higher odds of anxiety, supporting a graded pattern without a discrete threshold." },
        { wid: "W4414767826", quote: "Spending 3-4 h/day or more on any screen-based activity was associated with increased odds of a lifetime diagnosis of depressive, anxiety/stress-related, and hyperkinetic disorders." },
        { wid: "W2896921383", quote: "Among 14- to 17-year-olds, high users of screens (7+ h/day vs. low users of 1 h/day) were more than twice as likely to ever have been diagnosed with depression (RR 2.39, 95% CI 1.54, 3.70), ever diagnosed with anxiety (RR 2.26, CI 1.59, 3.22)" },
        { wid: "W4367180642", quote: "Higher screen time was longitudinally associated with higher anxiety and depression symptoms at one-year follow-up in adolescents." },
        { wid: "W4403162922", quote: "Higher total screen time was associated with all mental health symptoms in adjusted models, and the association was strongest for depressive (B = 0.10, 95% CI 0.06, 0.13, p < 0.001)" }] },
      { says: "Little or no link over time, or with well-being", papers: [
        { wid: "W3139313496", quote: "evidence to support longitudinal associations between screen time and other internalising mental health symptoms, including anxiety, self-esteem, and general internalising problems, was lacking" },
        { wid: "W4409709971", quote: "Each additional hour of screen time corresponded with only a .15 increase in depression at 12 months and showed no association with anxiety at 12 months." },
        { wid: "W2934563845", quote: "We found little evidence for substantial negative associations between digital-screen engagement-measured throughout the day or particularly before bedtime-and adolescent well-being." }] },
      { says: "Trials that cut use, in older groups", papers: [
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2899535553", quote: "Both groups showed significant decreases in anxiety and fear of missing out over baseline, suggesting a benefit of increased self-monitoring." },
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" },
        { wid: "W4407842408", quote: "significant post-intervention (t1) effects of small to medium size were observed on well-being (η2 = .053), depressive symptoms (η2 = .109), sleep quality (η2 = .048), and stress (η2 = .085)" }] },
    ],
    also: [
      { wid: "W7221031988", says: "A 2026 review kept to studies that followed young people over time, plus one experiment. Five of them gave a very small link between social media and later anxiety: 0.09, where 1 would be a perfect match." },
      { wid: "W4399969066", says: "A 2024 review of 143 studies with about 1.1 million teenagers looked at social media and symptoms such as anxiety and depression. In those with mental health conditions, the link with time spent was 0.08." },
    ],
    differ: [
      "Same moment or later. In the Australian study of 4,058 teenagers, screen time and anxiety went together when measured at the same time, and not a year later. The US study of 40,337 children aged 2 to 17 measured both at one time only.",
      "Studies over time also differ. The Canadian study of 17,174 students did find a link a year later. Its authors call the effects small, but think they matter across a whole population. A US study that followed 9,538 children, aged 9 to 10 at the start, for two years found a very small link with anxiety symptoms reported by parents. Both came out after the 2021 review.",
      "Something else behind both. In the Norwegian study of 23,790 teenagers, a large part of the link between screens and mental health seemed to come from shared genetic risk, not from screens.",
      "How screen time was measured. The study of three countries used time diaries, and its authors say the usual self-reports are inaccurate. The Canadian study used self-reports.",
      "What was measured. Most of these papers report on anxiety. The 2021 review covered depression, anxiety and similar problems together. The study of three countries looked at well-being more widely, not anxiety by itself. The US study of 40,337 children covered both well-being and diagnoses of anxiety, and its anxiety figure above is for ages 14 to 17.",
    ],
    unknown: [
      "Which comes before the other. The Australian authors suggest it may run both ways, and ask for experiments.",
      "What cutting screen time would do for teenagers’ anxiety. The trials here tested older people. One in distressed 17 to 25-year-olds found less anxiety after limiting social media. One in undergraduates found that anxiety fell in both groups.",
      "What trials without an anxiety result leave open. A 2025 trial in students aged about 23 cut phone time and saw better mood and less stress. A 2026 paper with four studies of young adults found that limiting social media did not improve well-being, and many people did not keep to the limits. Neither abstract reports anxiety.",
      "Which kinds of screen use matter. The strength of the link varied by type in both the Canadian study and the 2026 review.",
    ],
    records: ["QJDK52SA", "QQLCY23K"],
  },
  {
    slug: "is-stereotype-threat-real", library: "stereotype-threat",
    question: "Is stereotype threat real?",
    answer: "If stereotype threat is real, it looks small in real tests, a 2019 review found. Early experiments found that reminders of a stereotype lowered scores for Black students and for girls and women in maths. But two large projects planned in advance, one with 2,064 Dutch students and one with 1,709 people, found no effect on girls or women.",
    published: "2026-12-31", updated: "2027-01-02",
    numbers: [
      { wid: "W2170594921", value: "|.26|", what: "Average effect across experiments in the 2008 review." },
      { wid: "W2946059574", value: "d = -.14", what: "Average effect in the 2019 review, in conditions likely in real testing." },
      { wid: "W2914817272", value: "N = 2064", what: "Dutch students in a registered study, which found no effect on girls’ maths." },
      { wid: "W2113118428", value: "931 students", what: "School students in three studies that found no effect on girls’ maths." },
    ],
    asked: [
      { q: "What is stereotype threat?", a: "The idea that being at risk of confirming a negative stereotype about your group can lower how well you do, for example on a test." },
      { q: "Does it lower girls’ and women’s maths scores?", a: "Papers disagree. A 2008 review of experiments found an effect in women. A 2012 review found it only in studies that adjusted scores for earlier maths results. Two later projects with school students, 931 and 2,064 of them, found none in girls. [Nine repeats of a 2005 experiment](https://doi.org/10.1177/25152459261424724) found none in women." },
      { q: "Does this page cover older people or immigrants?", a: "No. It is mainly about Black students, girls and women. A result for one group may not hold for another." },
    ],
    discuss: [
      "Why might an effect appear in a laboratory but not in a real exam?",
      "Studies that find nothing are published less often. How could that change what a review finds?",
      "One study fixed its plan before the results were known. Why does that matter here?",
      "Two accounts explain the effect in different ways. What experiment could tell them apart?",
    ],
    sides: [
      { says: "Stereotype threat lowers performance", papers: [
        { wid: "W2170594921", quote: "Women experienced smaller performance decrements than did minorities when tests were difficult: mean ds = |.36| and |.43|, respectively." },
        { wid: "W2161923363", quote: "mere salience of the stereotype could impair Blacks' performance even when the test was not ability diagnostic" },
        { wid: "W1985701917", quote: "Both meta-analyses found that, under conditions that reduce psychological threat, stereotyped students performed better than nonstereotyped students at the same level of past performance." },
        { wid: "W2054322260", quote: "Although African American participants underperformed Whites under both standard and high threat instructions, they performed just as well as Whites did under low threat instructions." },
        { wid: "W1970566412", quote: "presenting a reading test as diagnostic of abilities hindered the performance of African American children aware of racial stereotypes but not of those unaware of such stereotypes" },
        { wid: "W1979858110", quote: "It also provided initial evidence for a decrement in 10-year-old girls' mathematics performance when stereotype threat was made salient" },
        { wid: "W1979594809", quote: "a reduction in working memory capacity mediates the effect of stereotype threat on women's math performance" }] },
      { says: "A small effect, or none", papers: [
        { wid: "W2946059574", quote: "the size of the stereotype threat effect that can be experienced on tests of cognitive ability in operational scenarios such as college admissions tests and employment testing may range from negligible to small" },
        { wid: "W2914817272", quote: "Among the girls, we found neither an overall effect of stereotype threat on math performance, nor any moderated stereotype threat effects." },
        { wid: "W2104654767", quote: "Of the unconfounded experiments, only 30% replicated the original." },
        { wid: "W2113118428", quote: "Across studies, we found no evidence that the mathematics performance of school-age girls was impacted by stereotype threat." },
        { wid: "W3193898834", quote: "Model comparisons confirmed that males performed better than females, but the probability of a stereotype threat effect was infinitesimal." },
        { wid: "W2023523906", quote: "This inquiry did not have any effects on the test performance of Black, female, or other subgroups of students that were both statistically and practically significant." }] },
      { says: "Disputes about the evidence", papers: [
        { wid: "W2744784989", quote: "Caution is therefore warranted both for citing Nguyen and Ryan (2008) as evidence of a meaningful stereotype threat effect and for claiming that the stereotype threat effect size is negligible based on these adjustments" },
        { wid: "W1991141478", quote: "their conservative criterion for evidence led them to overlook significant stereotype threat effects with real practical implications" },
        { wid: "W1986188156", quote: "Our original conclusion appears justified: Inquiring about gender and ethnicity did not affect test performance of women or Black students." }] },
      { says: "An effect, but explained differently", papers: [
        { wid: "W2095838314", quote: "Results from 4 experiments support the mere effort but not the working memory interference account." }] },
    ],
    also: [
      { title: "Registered Replication Report: Johns et al. (2005)", year: 2026, url: "https://doi.org/10.1177/25152459261424724", says: "Nine repeats of a 2005 experiment, with 1,709 people in all, 1,275 of them women. The effect on women’s maths scores was close to zero (g = 0.04), against -0.82 in the original, which tested 45 women." },
      { wid: "W3048413364", says: "A 2021 review of 181 experiments found that ways of reducing the threat helped (d = 0.44), with signs that studies finding nothing are missing for some of them." },
      { title: "Stereotype Threat at Work: A Meta-Analysis", year: 2024, url: "https://doi.org/10.1177/01461672241297884", says: "A review of 61 groups of workers, 40,134 people. Those who felt more stereotype threat at work reported less job satisfaction and more exhaustion. These are links, not proof of cause." },
    ],
    differ: [
      "Laboratory or real test. The main analysis in the 2019 review kept only conditions likely in real testing, and found an average effect of −0.14. That is smaller than the 0.26 of the 2008 review. It also found signs of publication bias, meaning that studies that find nothing go unpublished.",
      "Which group and which test. The 1995 experiments tested Black students on a difficult verbal test. Many of the others here tested girls or women in maths, and a few tested Black students on reading or reasoning. A result for one group may not hold for another.",
      "How much we have on Black students. The studies of Black students quoted here date from 1995 to 2014. Our library holds several more, but none that we found is a large study with a plan fixed in advance.",
      "Two ways of asking. The 2009 paper pooled data from 18,976 students and looked at what happens when threat is reduced. It found that students from groups with a negative stereotype then did better than others with the same past results. That supports an effect, but does not show how large it is in an ordinary exam.",
      "How older experiments were analysed. The 2012 review of women in maths found that the effect appeared just in studies that adjusted scores for earlier maths results.",
      "Plans fixed in advance. The Dutch study was a registered report: its plan was set before the results were known. That, and its size, is why it counts for more here than the small early experiments.",
      "How the stereotype was brought to mind. The study of 931 school students tried three ways, from subtle to direct, and found no effect with any of them.",
      "A dispute about real exams. The 2004 study asked about ethnicity and gender in real exams and saw no meaningful effect. A 2008 re-analysis of its numbers disagrees, and says women did better when the questions came after the test. The original authors replied that the re-analysis was flawed and stood by their result.",
    ],
    unknown: [
      "Whether the effect on Black students would show up in a large study with a plan fixed in advance.",
      "Whether it appears only in very specific situations, which is one explanation the authors of the 931-student study give for finding nothing.",
      "How it would work. One account says the threat takes up working memory; another says people try harder in a way that gets in the way.",
    ],
    records: ["Q74W5Q2Y", "QARXTV62"],
  },
  {
    slug: "moderate-drinking-heart-disease", library: "moderate-drinking-health",
    question: "Is moderate drinking good for your heart?",
    answer: "Light and moderate drinkers have less heart disease than non-drinkers in many studies, and fewer cardiovascular deaths in a 2025 US National Academies report. That does not prove that alcohol protects them: they also tend to live healthier lives. Large genetic studies, which try to avoid this, find no protection. Some link more alcohol to more heart disease.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2109129984", value: "0.75 (0.68 to 0.81) for coronary heart disease mortality", what: "Deaths from coronary heart disease in drinkers against non-drinkers, pooled from 31 studies: 25% fewer. This is a link, not proof." },
      { wid: "W2158685553", value: "relative risk = 0.64", what: "Heart disease in people who drank under 30 g of alcohol a day on average and had no heavy sessions: 36% lower than in people who had never drunk." },
      { wid: "W2109003937", value: "odds ratio 0.90 (0.84 to 0.96)", what: "Coronary heart disease in people with a gene variant linked to drinking less: 10% lower odds." },
      { wid: "W4220854628", value: "1.4-fold (95% CI, 1.1-1.8) higher risk of coronary artery disease", what: "For each step up (one standard deviation) in genetically predicted drinking, among 371,463 UK adults." },
    ],
    asked: [
      { q: "Is red wine better for the heart than beer or spirits?", a: "Studies disagree. A 2011 review of studies that gave people alcohol found similar changes in blood markers with wine, beer and spirits. A [2002 review](W2134653802) that pooled studies of heart and artery disease found a clearer link with wine than with beer, and a [2003 study of 38,077 male health professionals](W2126726883) found that no single drink did better." },
      { q: "Does heavy drinking now and then make a difference?", a: "In a 2014 review, people who drank moderately on average but had heavy sessions had about the same risk of heart disease as people who had never drunk. Those without heavy sessions had a lower risk. This is a link, not proof." },
      { q: "What do the genetic studies add?", a: "They compare people whose genes go with drinking more or less, so that lifestyle matters less. In 261,991 people, those with a variant linked to drinking less had 10% lower odds of coronary heart disease. In a large Chinese study, men whose genes go with more drinking had more strokes, but neither more nor fewer heart attacks." },
    ],
    discuss: [
      "Moderate drinkers often live in healthier ways. How could that make alcohol look protective?",
      "Why might it matter whether the comparison group has never drunk, or has stopped drinking?",
      "One review looked at blood markers and not at heart attacks. What can markers tell us, and what can they not?",
      "What kind of study could settle whether light drinking helps the heart? What would make it hard to run?",
    ],
    sides: [
      { says: "Light or moderate drinking goes with less heart disease", papers: [
        { wid: "W2109129984", quote: "Light to moderate alcohol consumption is associated with a reduced risk of multiple cardiovascular outcomes." },
        { wid: "W2158685553", quote: "Epidemiological evidence for a beneficial effect of low alcohol consumption without heavy drinking episodes is strong, corroborated by experimental evidence." },
        { wid: "W1970605722", quote: "provide indirect pathophysiological support for a protective effect of moderate alcohol use on coronary heart disease" },
        { wid: "W2127352171", quote: "Increasing alcohol intake is associated with decreasing risk of myocardial infarction" },
        { wid: "W1981893445", quote: "Moderate alcohol consumption was associated with a decreased risk of myocardial infarction in all three genotype groups" }] },
      { says: "The benefit is doubtful, or drinking less is better", papers: [
        { wid: "W2109003937", quote: "This suggests that reduction of alcohol consumption, even for light to moderate drinkers, is beneficial for cardiovascular health." },
        { wid: "W4220854628", quote: "light alcohol intake was associated with minimal increases in cardiovascular risk, whereas heavier consumption was associated with exponential increases in risk" },
        { wid: "W2163997450", quote: "Although some form of a cardioprotective association was confirmed in all strata, substantial heterogeneity across studies remained unexplained" },
        { wid: "W2166871043", quote: "The influence of uncontrolled or unknown factors on the relationship between alcohol and disease cannot be ruled out." },
        { wid: "W2928401928", quote: "appears in this one study to have little net effect on the risk of myocardial infarction" },
        { wid: "W3193068919", quote: "Alcohol was not protective for any disease outcome with any analysis method, dataset, or strata." }] },
      { says: "It depends on the disease", papers: [
        { wid: "W2599457655", quote: "Heterogeneous associations exist between level of alcohol consumption and the initial presentation of cardiovascular diseases." }] },
    ],
    also: [
      { title: "Review of Evidence on Alcohol and Health", year: 2025, url: "https://doi.org/10.17226/28582", says: "The US National Academies concluded, with moderate certainty, that moderate drinkers have fewer cardiovascular deaths than people who have never drunk. For fewer non-fatal heart attacks and strokes its certainty was low." },
      { title: "Alcohol consumption and the risk of all-cause and cause-specific mortality—a linear and nonlinear Mendelian randomization study", year: 2024, url: "https://doi.org/10.1093/ije/dyae046", says: "Among 278,093 UK adults, genes linked to drinking more went with more cardiovascular deaths, with no sign of protection at modest amounts." },
    ],
    differ: [
      "Lifestyle. In the UK genetic study of 2022, light and moderate drinkers had healthier habits. Taking those habits into account made the apparent benefit smaller. But a [2006 study](W1988246415) of men who all had healthy habits still found fewer heart attacks in some of the moderate drinkers.",
      "Who the non-drinkers are. The 2014 review says that comparing drinkers with people who do not drink now leads to bias. It still found a lower risk in light drinkers when they were compared with people who had never drunk.",
      "Two ways of asking. Most of these studies record what people drink and what happens later. The genetic studies compare people whose genes go with more or less drinking. As general background, that method rests on assumptions of its own.",
      "How people drink. Two people with the same weekly average can drink in different ways. In the 2014 review, heavy sessions went with the loss of the lower risk.",
      "What was measured. The 2011 review of studies that gave people alcohol looked at blood markers such as HDL cholesterol, not at heart attacks.",
      "Which disease. In 1.9 million UK adults, heavy drinkers had more heart failure, more strokes and more deaths from heart disease without earlier warning than moderate drinkers, but slightly fewer heart attacks as the first sign of disease.",
    ],
    unknown: [
      "Whether light drinking has any benefit of its own for the heart. None of the papers quoted here is a long trial that gave people alcohol and counted heart attacks.",
      "How much light drinking matters. The UK genetic study found only minimal increases in risk at light intake.",
      "Whether genes change the picture. A 2001 study found that a variant that slows the breakdown of alcohol went with a stronger benefit. A Danish study of 9,584 people did not find this.",
    ],
    records: ["QJXXSVGT", "QYUTRPSF"],
  },
  {
    slug: "alcohol-dementia-risk", library: "moderate-drinking-health",
    question: "Does drinking alcohol affect the risk of dementia?",
    answer: "Heavy drinking is linked to more dementia in most studies. Light drinkers often show a lower risk than non-drinkers, but newer genetic studies do not support any protection. A 2025 paper linked more alcohol to more dementia in genetic data from 2.4 million people. People who developed dementia had been cutting down, which can make light drinking look safer.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W4319293951", value: "0.79; 95% CI, 0.77-0.81", what: "Dementia in steady light drinkers against steady non-drinkers, among 3.9 million Korean adults: 21% lower." },
      { wid: "W4319293951", value: "1.08; 95% CI, 1.03-1.12", what: "The same study, steady heavy drinkers: 8% higher." },
      { wid: "W1980542853", value: "the average ratio of risk for cognitive risk (dementia or cognitive impairment/decline) associated with moderate \"social\" (not alcoholic) drinking of alcohol is 0.77", what: "A 2011 pooled analysis, mostly of people aged 55 or older: 23% lower in moderate drinkers than in non-drinkers. It found no clear benefit for how fast test scores fall." },
      { wid: "W4281753999", value: "7-14 units (56-112 g) weekly", what: "Amount at which UK adults already had less grey matter in brain scans. 25,378 people. This is a link, and it is not a measure of dementia." },
    ],
    asked: [
      { q: "Is wine better for the brain than beer?", a: "That is not settled. A 2011 review found that wine looked better than beer or spirits, but this rested on few studies, and some studies that compared drinks found no difference." },
      { q: "Does cutting down help heavy drinkers?", a: "In the Korean study, people who went from heavy to moderate drinking had an 8% lower risk of dementia than those who kept drinking heavily. People chose for themselves, so this is a link and not proof." },
      { q: "Why do people who stop drinking sometimes have a higher risk?", a: "In the Korean study, people who quit had a higher risk of dementia than people who kept drinking the same amount. One possible reason is that illness makes some people stop. The study could not show why." },
    ],
    discuss: [
      "Why might people who do not drink at all have worse health than people who drink a little?",
      "One study left non-drinkers out on purpose. What problem was that meant to solve, and what might it miss?",
      "Some studies count dementia, some test memory and some scan the brain. How could that lead to different answers?",
      "Dementia develops over many years. How long should a study follow people, and when should it start?",
    ],
    sides: [
      { says: "Light or moderate drinking goes with less dementia or better thinking", papers: [
        { wid: "W4319293951", quote: "decreased risk of dementia was associated with maintaining mild to moderate alcohol consumption" },
        { wid: "W2914535606", quote: "light to moderate alcohol use in middle to late adulthood was associated with a decreased risk of cognitive impairment and dementia" },
        { wid: "W2136975483", quote: "light-to-moderate alcohol consumption is inversely related to incident dementia, also among individuals aged 75 years and older" },
        { wid: "W2077992747", quote: "low to moderate alcohol intake may protect against cognitive decline and dementia" }] },
      { says: "No protection, or harm", papers: [
        { wid: "W2101460954", quote: "Overall, nondrinkers did not differ from light drinkers in dementia risk." },
        { wid: "W2794249441", quote: "Hence, it is concluded that light alcohol intake may not protect cognitive function." },
        { wid: "W2161931816", quote: "Moderate alcohol use is unlikely to be cognitively protective." },
        { wid: "W2991448310", quote: "There was no evidence of a causal association between alcohol consumption, alcohol dependence, or AUDIT, and LOAD." },
        { wid: "W4281753999", quote: "Lower total grey matter volumes were observed in those drinking as little as 7-14 units (56-112 g) weekly." },
        { wid: "W2613914741", quote: "Alcohol consumption, even at moderate levels, is associated with adverse brain outcomes including hippocampal atrophy." }] },
      { says: "A genetic study that leaves the question open", papers: [
        { wid: "W2008585753", quote: "Our results are consistent with the possibility, but do not prove, that regular moderate drinking decreases the risk of cognitive impairment in older men." }] },
      { says: "Heavy drinking: more risk in several studies, not in all", papers: [
        { wid: "W2134553893", quote: "heavy to excessive drinking does not affect the risk" },
        { wid: "W2914535606", quote: "Heavy alcohol use was associated with changes in brain structures, cognitive impairments, and an increased risk of all types of dementia." },
        { wid: "W4319293951", quote: "sustained heavy drinking was associated with an increased risk of all-cause dementia" }] },
    ],
    also: [
      { title: "Alcohol use and risk of dementia in diverse populations: evidence from cohort, case–control and Mendelian randomisation approaches", year: 2025, url: "https://doi.org/10.1136/bmjebm-2025-113913", says: "In 559,559 US and UK adults, light drinkers had the lowest risk. But in genetic data from 2.4 million people, the risk rose steadily with more alcohol. People who developed dementia had drunk less over time beforehand." },
      { title: "Association between alcohol consumption and incidence of dementia in current drinkers: linear and non-linear mendelian randomization analysis", year: 2024, url: "https://doi.org/10.1016/j.eclinm.2024.102810", says: "Among 313,958 UK drinkers, those who drank about 12 units a week had the lowest risk. The genetic analysis did not support this dip: genes linked to drinking more went with more dementia." },
      { title: "Alcohol consumption and risk of dementia: a systematic review and meta‐analysis", year: 2025, url: "https://doi.org/10.1111/imj.70288", says: "A review of studies up to July 2024. Overall it found no clear link. Light to moderate drinking went with 12% less dementia, and heavy drinking with 18% more." },
      { title: "Review of Evidence on Alcohol and Health", year: 2025, url: "https://doi.org/10.17226/28582", says: "The US National Academies could not draw a conclusion about dementia in moderate drinkers compared with people who do not drink." },
    ],
    differ: [
      "Who the non-drinkers are. Some people stop drinking, or never start, because of their health. The Swedish twin study of 2018 left non-drinkers out for this reason. It found lower scores with more alcohol, even at low levels, but it had only 486 people.",
      "Dementia, thinking or the brain. The Korean and German studies counted dementia. The 2018 Swedish study and the genetic study of men in China tested memory and thinking. The two UK studies, of 550 and 25,378 adults, scanned the brain. These can give different answers.",
      "Two ways of asking. The genetic studies compare people whose genes go with more or less drinking, so that lifestyle matters less. They do not all agree. The 2012 study of men in China found no protection for thinking. The 2014 study of 3,542 older men found no sign that alcohol harms thinking, and could not rule a benefit in or out. The 2020 study found no link with Alzheimer’s disease, but did link more drinking to an earlier start. Two newer ones, from [2024](https://doi.org/10.1016/j.eclinm.2024.102810) and [2025](https://doi.org/10.1136/bmjebm-2025-113913), linked more drinking to more dementia.",
      "Which comes before the other. In the [2025 paper](https://doi.org/10.1136/bmjebm-2025-113913), people who went on to develop dementia drank less over the years before. If early illness makes people cut down, non-drinkers and light drinkers can’t be compared fairly.",
      "Changes in the brain are not the same as dementia. In the UK study of 550 adults, people who drank more did not do worse on word recall, though one test of word-finding fell faster.",
      "Follow-up time. The Korean study followed people for about six years and the German one for three. A Swedish study asked 12,326 people about their drinking in midlife and followed them for 43 years: non-drinkers and light drinkers had about the same risk, and heavy drinkers had more. As general background, dementia can begin long before it is diagnosed, and early illness can change how much people drink.",
    ],
    unknown: [
      "Whether light drinking has any effect of its own on dementia. None of the papers quoted here is a trial that assigned people to drink or not.",
      "What brain changes in moderate drinkers mean for memory later in life.",
      "Whether findings from Korea, southern China, Germany, Sweden, the US and the UK hold in other places.",
    ],
    records: ["QBH5IVW3", "QEIYZQRV"],
  },
  {
    slug: "ultra-processed-food-cancer", library: "ultra-processed-foods-health",
    question: "Is ultra-processed food linked to cancer?",
    answer: "Some large studies link ultra-processed food to slightly more cancer, but results differ by type of cancer, by sex and by country. Overall cancer risk rose 12% for each extra 10% of this food in a French study, and 2% in a UK one. These studies watch what people eat, so they cannot show that the food causes cancer.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2792720753", value: "1.12 (95% confidence interval 1.06 to 1.18)", what: "All cancers, for each extra 10% of ultra-processed food in the diet: 12% more. 104,980 French adults." },
      { wid: "W4318678064", value: "1.02; 95% CI, 1.01-1.04", what: "All cancers, for each extra 10 percentage points: 2% more. 197,426 UK adults." },
      { wid: "W4297274102", value: "1.29, 95% confidence interval 1.08 to 1.53", what: "Bowel cancer in US men who ate the most, against those who ate the least: 29% more. In women there was no such link." },
      { wid: "W3134335340", value: "OR 1.03; 95% CI 0.96 to 1.11", what: "Breast cancer in a Spanish study: no clear link. The same study did link this food to bowel cancer." },
    ],
    asked: [
      { q: "Which cancer has the clearest link?", a: "Bowel cancer comes up most often here. It was linked to this food in US men, in a Spanish study and, for colon cancer, in a study of ten European countries, but not in US women. The European study also pointed to head and neck and liver cancers, and the UK study to ovarian cancer." },
      { q: "Is processed meat the reason?", a: "It may be part of it. In US men, those who ate the most ready-to-eat products made from meat, poultry or seafood had 44% more bowel cancer than those who ate the least. Sugary drinks were also linked to it. But in a [US study of growths](W4310942107) that can come before bowel cancer, the link stayed when processed meat was left out." },
      { q: "Do people who eat more of it die of cancer more often?", a: "Studies disagree. In the UK, cancer deaths were 6% higher for each extra 10 percentage points of this food. In two groups of US health workers, followed for more than three decades, there was no link." },
    ],
    discuss: [
      "A study finds 12% more cancer. What else would you need to know to judge what that means for one person?",
      "In one study the link was there in men and not in women. What could explain that?",
      "One study asked people with cancer what they used to eat. What can go wrong with that?",
      "Should researchers look at “ultra-processed food” as one group, or at each kind of food by itself? Why?",
    ],
    sides: [
      { says: "More ultra-processed food goes with more cancer", papers: [
        { wid: "W2792720753", quote: "a 10% increase in the proportion of ultra-processed foods in the diet was associated with a significant increase of greater than 10% in risks of overall and breast cancer" },
        { wid: "W4318678064", quote: "higher UPF consumption may be linked to an increased burden and mortality for overall and certain site-specific cancers especially ovarian cancer in women" },
        { wid: "W4297274102", quote: "men in the highest fifth of consumption had a 29% higher risk of developing colorectal cancer" },
        { wid: "W4323308389", quote: "The substitution of 10% of ultra-processed foods with 10% of minimally processed foods was associated with a reduced risk of head and neck cancers (0·80, 0·74-0·88), colon cancer (0·93, 0·89-0·97), and hepatocellular carcinoma (0·73, 0·62-0·86)." },
        { wid: "W3134335340", quote: "Results of this large population-based case-control study suggest an association between the consumption of ultra-processed foods and drinks and colorectal cancer." }] },
      { says: "No link for some cancers, some people, or deaths from cancer", papers: [
        { wid: "W4396779463", quote: "No associations were found for cancer or cardiovascular mortality." },
        { wid: "W4297274102", quote: "No association was observed between overall ultra-processed food consumption and risk of colorectal cancer among women." },
        { wid: "W3134335340", quote: "The corresponding odds for breast (OR 1.03; 95% CI 0.96 to 1.11) or prostate cancer (OR 1.02; 95% CI 0.93 to 1.12) were indicative of no association." }] },
    ],
    also: [
      { title: "Ultra-processed food consumption and cancer risk: A systematic review and meta-analysis", year: 2023, url: "https://doi.org/10.1016/j.clnu.2023.03.018", says: "A review of 11 reports found 13% more cancer overall for each extra 10% of this food in the diet. Eight of the 11 compared people who already had cancer with people who did not, which is a weaker design." },
      { wid: "W3099187574", says: "A 2020 review of 43 studies of long-term illness linked this food to breast cancer and to cancer overall." },
    ],
    differ: [
      "Getting cancer is not the same as dying of it. The US study of health workers that found no link counted deaths from cancer. Most of the others counted new cases.",
      "Which cancer. The studies looked at different ones, and a study that checks dozens of cancers will find some links by chance.",
      "How the studies were done. The Spanish study compared people who already had cancer with people who did not, and asked about their diet. The others recorded diet first and then followed people for years.",
      "Not all separate. The two US papers quoted here share some of the same people: the Nurses’ Health Study and the Health Professionals Follow-up Study.",
      "Diet as a whole. People who eat a lot of this food may eat and live differently in other ways. The French and US studies, and most results of the European one, still showed links after taking the quality of the diet into account. But [another paper on the same European group](W4388880188) also linked this food to deaths from accidents, which it is unlikely to cause. That suggests that other differences between people play a part.",
    ],
    unknown: [
      "What in the food might matter. The French authors name nutrients, additives, packaging and substances formed during processing, and say that more studies are needed to tell them apart.",
      "Whether eating less of it lowers the risk. None of the papers quoted here is a trial.",
      "Why US men and women differed for bowel cancer.",
    ],
    records: ["QLC7POIY", "QOT3225S"],
  },
  {
    slug: "ultra-processed-food-weight-gain", library: "ultra-processed-foods-health",
    question: "Does ultra-processed food make you gain weight?",
    answer: "Trials suggest that ultra-processed food can make people gain weight, but they are small and short, and in one people lost weight on both diets. A 2026 review of ten trials found more weight gain on ultra-processed diets, with low certainty. Energy packed into the food may explain it. Larger studies over time link this food to obesity.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W4402529368", value: "1.1 kg more weight", what: "Extra weight gained in one week on ultra-processed meals. Nine Japanese men with overweight or obesity." },
      { wid: "W4402529368", value: "813.5 kcal more per day", what: "Extra energy eaten in that week, when the men could eat as much as they wanted." },
      { wid: "W4412930073", value: "-2.06 (95% confidence interval (CI), -2.99, -1.13)", what: "Weight change in per cent after eight weeks on minimally processed food. On ultra-processed food it was -1.05. Trial of 55 adults in England." },
      { wid: "W3080435270", value: "1.09 (1.05-1.13)", what: "New cases of obesity for each extra 10% of this food in the diet: 9% more. 110,260 French adults." },
    ],
    asked: [
      { q: "Can you lose weight while eating ultra-processed food?", a: "In the English trial people did, when the meals followed the UK’s healthy eating guide: about 1% of their body weight in eight weeks. They lost about 2% on minimally processed meals." },
      { q: "Why would people eat more of it?", a: "One idea is speed. Soft food is eaten faster. In a study of 50 people, meals with a harder texture led to about a quarter less energy eaten. Processing mattered too: people ate the least energy from hard, minimally processed meals and the most from soft, ultra-processed ones." },
      { q: "Is the link with obesity proof?", a: "No. In the large studies people chose their own food, and those who eat more ultra-processed food may differ in other ways. The trials are stronger evidence on cause, but they were small and short." },
    ],
    discuss: [
      "One trial had nine people and lasted a week for each diet. What can it show, and what can it not?",
      "In one trial people lost weight on both diets. Does that mean the kind of food does not matter?",
      "Is it the processing, the softness or the energy in each bite? How would you test them one at a time?",
      "Why might a result from a trial that gives people all their meals not hold in daily life?",
    ],
    sides: [
      { says: "Trials: more weight gained, or less weight lost", papers: [
        { wid: "W4402529368", quote: "During the UPF period, participants gained 1.1 kg more weight (95% confidence interval 0.2 to 2.0; P = .021) and consumed 813.5 kcal more per day" },
        { wid: "W4412930073", quote: "Findings indicate greater weight loss on MPF than UPF diets" }] },
      { says: "Studies that follow or compare people: a link with obesity", papers: [
        { wid: "W3176817348", quote: "UPF consumption was associated with an increased risk of obesity (OR = 1.55; 95% CI: 1.36, 1.77; I2 = 55%)" },
        { wid: "W3080435270", quote: "UPF intake was associated with a higher risk of overweight" },
        { wid: "W3093262577", quote: "higher consumption of ultra-processed food is strongly associated with a higher risk of multiple indicators of obesity in the UK adult population" }] },
      { says: "It may be speed and energy, not processing alone, or the cause is not shown", papers: [
        { wid: "W4366286026", quote: "This has led to recommendations to avoid UPFs despite very limited evidence establishing causality." },
        { wid: "W3006205446", quote: "reported relations between UPF consumption and obesity should account for differences in energy intake rates when comparing unprocessed and ultra-processed diets" },
        { wid: "W4221043735", quote: "food texture-based differences in ER and meal energy density contribute to observed differences in energy intake between minimally processed and ultra-processed meals" }] },
    ],
    also: [
      { title: "A systematic review and meta-analysis of randomized controlled trials examining the effect of ultra-processed food on energy intake and weight gain", year: 2026, url: "https://doi.org/10.1080/10408398.2026.2731838", says: "A review of ten trials. People gained more weight on ultra-processed diets. They ate more energy where that food packed more energy into each gram, and about the same where it did not. The certainty is low." },
      { title: "Ultra-Processed Diets Cause Excess Calorie Intake and Weight Gain: An Inpatient Randomized Controlled Trial of Ad Libitum Food Intake", year: 2019, url: "https://doi.org/10.1016/j.cmet.2019.05.008", says: "Twenty adults lived in a US research hospital and ate each diet for two weeks. On ultra-processed food they ate about 500 kcal more a day and gained 0.9 kg. On unprocessed food they lost 0.9 kg." },
      { wid: "W4413788820", says: "In a trial in men, body weight was higher after an ultra-processed diet than after an unprocessed one, whether or not they were given extra calories." },
      { wid: "W4389866432", says: "A 2023 review pooled 13 reports that followed people over time. High intake went with 32% more obesity." },
    ],
    differ: [
      "What the diets were like. In the English trial both diets followed national healthy eating guidelines, and people lost weight on both. In the Japanese trial the two sets of meals were matched for energy and main nutrients. In both trials people could eat as much as they wanted.",
      "Size and length. The Japanese trial had nine men and one week on each diet. The English trial had 55 adults and eight weeks on each.",
      "How fast people eat. A 2020 paper pooled 327 foods and found that people take in energy faster from ultra-processed food on average, but with wide differences within each group of foods.",
      "Kinds of evidence. Nine of the 12 studies in the 2021 review measured people only once, so they cannot show whether the food or the weight came first. The French and UK studies followed people over time.",
    ],
    unknown: [
      "Whether the weight difference lasts beyond a few weeks. Neither trial quoted here tested that. Both studied only people with overweight or obesity. An [earlier in-patient trial](https://doi.org/10.1016/j.cmet.2019.05.008) lasted two weeks on each diet.",
      "Which ultra-processed foods matter. Foods in this group differ a lot in softness and in energy.",
      "Whether a trial of thousands of people over a year or more would find the same.",
    ],
    records: ["QCR7CQUC", "QQGDAXEN"],
  },
  {
    slug: "red-meat-heart-disease", library: "diet-and-mortality",
    question: "Is red meat bad for your heart?",
    answer: "Studies link red meat to more heart disease, more strongly for processed meat such as bacon. A 2021 review covering 1.4 million people found 18% more heart disease for each 50 g of processed meat a day, and 9% for unprocessed red meat. A 2022 review called the evidence on unprocessed meat weak. This does not prove cause.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2109401990", value: "relative risk per 50-g serving per day=1.42", what: "Coronary heart disease for each 50 g of processed meat a day: 42% more, pooled from five studies." },
      { wid: "W2109401990", value: "relative risk per 100-g serving per day=1.00", what: "Coronary heart disease for each 100 g of unprocessed red meat a day: no link, pooled from four studies. A [2021 review](https://doi.org/10.1080/10408398.2021.1949575) with 12 studies did find one." },
      { wid: "W3107159782", value: "1.11 (1.02 to 1.21) for unprocessed red meat", what: "Coronary heart disease for each extra serving a day: 11% more. 43,272 US men." },
      { wid: "W3003923652", value: "1.03 [95% CI, 1.01-1.06]", what: "Heart disease, stroke and heart failure taken together, for each extra two servings a week of unprocessed red meat: 3% more. 29,682 US adults." },
    ],
    asked: [
      { q: "Is processed meat worse than fresh red meat?", a: "In most of the papers here the link is stronger for processed meat. In a [2021 review](https://doi.org/10.1080/10408398.2021.1949575) it was twice as large for each 50 g a day: 18% against 9%. In the 2010 review only processed meat was linked to heart disease. Two US studies from 2020 linked both to heart disease or to heart and artery disease as a whole, with slightly larger figures for processed meat. A [US study of people aged 65 and over](W4289201535) found a clear link only for unprocessed meat. In a [US study of over half a million people](W2159002413), cardiovascular deaths rose more with red meat than with processed meat." },
      { q: "What happens if people swap red meat for something else?", a: "In a study of US men, one serving a day of nuts, beans or soy in place of red meat went with about 14% less coronary heart disease. This was worked out from what people already ate. Nobody was asked to swap." },
      { q: "Does eating red meat shorten your life?", a: "The link is clearer for processed meat. In a [2013 review](W2105974149), people who ate the most processed meat had 23% more deaths than those who ate the least. For unprocessed red meat the figure was 10%, and could have been chance. A [2012 study](W2125514205) of two large US groups did find a link: 13% more deaths for each daily serving." },
    ],
    discuss: [
      "Why might researchers look at processed and unprocessed meat separately?",
      "People who eat a lot of red meat may differ from others in other ways. Which differences would you check first?",
      "If someone eats less meat, they eat more of something else. Why does that matter for the result?",
      "Two groups of experts looked at the same kind of evidence and gave different advice. How is that possible?",
    ],
    sides: [
      { says: "A link with heart disease, even for unprocessed meat", papers: [
        { wid: "W3107159782", quote: "total, unprocessed, and processed red meat intake were each associated with a modestly higher risk of CHD" },
        { wid: "W3003923652", quote: "higher intake of processed meat, unprocessed red meat, or poultry, but not fish, was significantly associated with a small increased risk of incident CVD" },
        { wid: "W2080834606", quote: "higher intakes of red meat, red meat excluding processed meat, and high-fat dairy were significantly associated with elevated risk of CHD" }] },
      { says: "Only processed meat, or mixed results for unprocessed meat (the last two are about deaths)", papers: [
        { wid: "W2513212958", quote: "summary results for the consumption of unprocessed red meat of 100 g day−1 varied from nonsignificant to statistically significantly increased risk (11% for stroke and for breast cancer, 15% for cardiovascular mortality, 17% for colorectal and 19% for advanced prostate cancer)" },
        { wid: "W2109401990", quote: "Red meat intake was not associated with CHD (n=4 studies; relative risk per 100-g serving per day=1.00; 95% confidence interval, 0.81 to 1.23; P for heterogeneity=0.36)" },
        { wid: "W1767451415", quote: "The association between unprocessed red meat consumption and mortality risk was found in the US populations, but not in European or Asian populations." },
        { wid: "W2168476314", quote: "After correction for measurement error, higher all-cause mortality remained significant only for processed meat" }] },
      { says: "A dispute about how strong the evidence is", papers: [
        { wid: "W3001349133", quote: "These recommendations are not justified, in large part because of the flawed methodologies used to review and grade nutritional evidence." }] },
    ],
    also: [
      { title: "Meat consumption and risk of ischemic heart disease: A systematic review and meta-analysis", year: 2021, url: "https://doi.org/10.1080/10408398.2021.1949575", says: "Thirteen papers with 1,427,989 people. Each extra 50 g a day went with 18% more heart disease for processed meat and 9% more for unprocessed red meat. Poultry showed no link." },
      { title: "Health effects associated with consumption of unprocessed red meat: a Burden of Proof study", year: 2022, url: "https://doi.org/10.1038/s41591-022-01968-z", says: "This review found weak evidence of a link between unprocessed red meat and heart disease, and no evidence of a link with stroke." },
      { title: "Is replacing red meat with other protein sources associated with lower risks of coronary heart disease and all-cause mortality? A meta-analysis of prospective studies", year: 2022, url: "https://doi.org/10.1093/nutrit/nuac017", says: "Thirteen papers. Eating poultry, dairy, eggs, nuts or beans and lentils in place of red meat went with 10% to 16% less heart disease. For fish the drop could be chance." },
      { wid: "W2159002413", says: "In a US study of over half a million people, those who ate the most red meat had 27% (men) and 50% (women) more deaths from cardiovascular disease than those who ate the least." },
    ],
    differ: [
      "Processed or not. Processed meat is smoked, cured or salted. Studies that put all red meat together can hide a difference between the two.",
      "Deaths are not the same as heart disease. The 2015 review found a link between unprocessed red meat and deaths in US studies, but not in European or Asian ones. Its abstract does not say which causes of death.",
      "When the studies were done. The 2010 review had only four studies on unprocessed red meat and heart disease, and found no link. A [2021 review](https://doi.org/10.1080/10408398.2021.1949575) had 12 and found a small one. The US studies of 2020 are also newer. One covered 30 years, from 1986 to 2016.",
      "How the risk is counted. The papers use different servings: 50 g, 100 g, a serving a day or two servings a week. The percentages can’t be compared directly.",
      "The dispute. A [group called NutriRECS](https://doi.org/10.7326/m19-1621) said that people could go on eating meat as they do, mainly because the evidence was of low certainty. The 2020 paper quoted here says that this judged diet studies by rules made for drug trials. Our library does not hold the NutriRECS papers themselves, so we quote only its critics.",
    ],
    unknown: [
      "Whether red meat itself harms the heart. None of the papers quoted here is a long trial that assigned people to eat it or not.",
      "How strong the link with unprocessed red meat is. A [2022 review](https://doi.org/10.1038/s41591-022-01968-z) rates the evidence as weak, and the authors of the [2021 review](https://doi.org/10.1080/10408398.2021.1949575) call theirs substantial.",
      "How much depends on what people eat instead.",
    ],
    records: ["QB56EXQP"],
  },
  {
    slug: "do-nudges-work", library: "nudge-effectiveness",
    question: "Do nudges really work?",
    answer: "Nudges, small changes in how a choice is set out, can change what people do, but often by less than published papers suggest. In published papers they moved behaviour by 8.7 percentage points on average; in trials by two large US nudge teams, by 1.4. Weak results that were never published explain much of the gap.",
    published: "2027-01-01", updated: "2027-01-02",
    numbers: [
      { wid: "W3045217171", value: "8.7 percentage point", what: "Average effect of a nudge in papers published in academic journals." },
      { wid: "W3045217171", value: "1.4 percentage points", what: "Average effect in all the trials of two large US nudge teams: 126 trials with over 23 million people. The authors call this still sizable: 8.1% more than without the nudge." },
      { wid: "W2742773638", value: "d = 0.68", what: "Average effect of defaults, where one option is already chosen for you. 58 studies." },
      { wid: "W4413873099", value: "0.05 percentage points", what: "How much seven email campaigns raised the chance that a customer made a one-time savings deposit, on average. Nearly 2 million customers of a US bank." },
    ],
    asked: [
      { q: "Which nudges work best?", a: "Changing how options are arranged did better than describing them differently or supporting people’s intentions in a 2021 review. Defaults, where one option is already chosen, had a fairly large average effect. Some default studies still found nothing, and two found the opposite." },
      { q: "Do nudges help people eat better?", a: "On average, yes, by a modest amount. A 2016 review found a 15.3% increase in healthier choices, mostly in US studies. A 2017 review found a modest effect on choosing fruit and vegetables, and said that problems in the research had to be fixed before firmer conclusions." },
      { q: "Can a nudge fail?", a: "Yes. A postcard with a fellow farmer’s story had no measurable effect in a trial with over 7,200 Swedish farmers. Six US trials with 1 million observations found no evidence that messages got more low-income families to claim a tax credit. But letters can work well: in a Danish trial of 299,881 people with long-term illness, flu vaccination was 39.6% with an electronic letter and 27.9% without." },
    ],
    discuss: [
      "Journals publish striking results more often than dull ones. How could that change what an average shows?",
      "An effect of 0.05 percentage points is tiny. When could it still be worth having?",
      "Is it fair to nudge people without telling them? Does it depend on the goal?",
      "Design a nudge for your school or workplace. How would you find out whether it works?",
    ],
    sides: [
      { says: "Nudges change behaviour", papers: [
        { wid: "W4403319958", quote: "electronically delivered letter-based nudges markedly increased influenza vaccination compared with usual care among young and middle-aged patients with chronic diseases" },
        { wid: "W4205744578", quote: "choice architecture interventions overall promote behavior change with a small to medium effect size of Cohen's d = 0.45 (95% CI [0.39, 0.52])" },
        { wid: "W2742773638", quote: "While our analysis reveals a considerable influence of defaults (d = 0.68, 95% confidence interval = 0.53–0.83), we also discover substantial variation" },
        { wid: "W2496693855", quote: "nudges resulted in an average 15.3 % increase in healthier dietary or nutritional choices" },
        { wid: "W2716870410", quote: "nudging interventions that aim to increase fruit and/or vegetable choice/sales/servings have a moderately significant effect (d = 0.30)" },
        { wid: "W4281669563", quote: "Results indicate a difference of 3.2 percentage points, which represents a 32% relative increase in the vaccination rate for the opt-out group compared with the opt-in group." }] },
      { says: "Smaller in real use, or nothing at all", papers: [
        { wid: "W3045217171", quote: "Publication bias in the academic journals, exacerbated by low statistical power, can account for the full difference in effect sizes." },
        { wid: "W4413873099", quote: "These campaigns increased the probability of making a one-time savings deposit, on average, by 0.05 percentage points (a 0.51% increase over control)." },
        { wid: "W4414262163", quote: "had no measurable effect on farmers' likelihood of requesting an advisory audit" },
        { wid: "W3184780484", quote: "we find no evidence that they affected households’ likelihood of filing a tax return or claiming the credit" }] },
    ],
    also: [
      { title: "RCTs to Scale: Comprehensive Evidence From Two Nudge Units", year: 2022, url: "https://doi.org/10.3982/ECTA18709", says: "The journal version of the US nudge teams’ paper, which we quote above from its 2020 working paper. It puts about 70% of the gap down to which results journals publish, made worse by small trials, and most of the rest to differences between the nudges." },
      { title: "No evidence for nudging after adjusting for publication bias", year: 2022, url: "https://doi.org/10.1073/pnas.2200300119", says: "A reply to the 2021 review. Its title gives its main claim: no evidence for nudging is left once unpublished results are allowed for." },
      { title: "A 680,000-person megastudy of nudges to encourage vaccination in pharmacies", year: 2022, url: "https://doi.org/10.1073/pnas.2115126119", says: "In a trial with 689,693 US pharmacy customers, text reminders raised flu vaccination by 2.0 percentage points on average. The best message said that a vaccine was waiting for them." },
      { wid: "W4406758908", says: "In a trial with 13 million US student loan borrowers, emails after a missed payment, written to prompt action, cut the share who fell 60 days behind by an estimated 0.42 percentage points." },
      { wid: "W3005557096", says: "A 2019 review of experiments on paying tax. Simple reminders raised the share of people who paid by 2.7 percentage points, and the review warned that some results may be missing." },
    ],
    differ: [
      "Which studies are counted. The US nudge teams’ paper includes every trial they ran, good or bad. Reviews of published papers miss studies that found nothing and were never published. The 2021 review itself reports a moderate tilt towards positive results.",
      "The dispute. A [2022 reply](https://doi.org/10.1073/pnas.2200300119) to the 2021 review, in the same journal, is titled “No evidence for nudging after adjusting for publication bias”. The journal also published a [correction](https://doi.org/10.1073/pnas.2204059119) that year, which took out a retracted paper and fixed errors. It lowers the review’s average from the 0.45 quoted above to 0.43. The reply disputes the average itself. Our library holds neither paper, so we do not quote them.",
      "What the nudge is. Setting a default changes what happens if you do nothing. An email or a postcard only asks. The largest average quoted here, d = 0.68, is for defaults alone.",
      "Size. The trials in the US teams’ paper and the bank study have millions of people, so they can measure very small effects well.",
      "Percentages can mislead. In the Italian vaccine trial, 13.1% took a vaccine when an appointment was already made, against 9.9% when they had to book. That is 3.2 points, or a 32% rise. Both are right.",
      "Kind of choice. In the 2021 review, food choices responded more than other kinds.",
    ],
    unknown: [
      "How large the average effect is once unpublished studies are counted, outside the two US teams.",
      "Whether effects last. Most of the results quoted here are about a single choice or a short campaign. In [38 field experiments](W2602622425) with a nudge to save energy at home, most of the saving remained after the nudge ended.",
      "Whether nudges work as well outside wealthy countries. All the studies in the 2016 food review came from them.",
    ],
    records: ["QIKKRTKK", "QLTR7UJW"],
  },
  {
    slug: "working-from-home-productivity", library: "remote-work-productivity",
    question: "Are people more productive when they work from home?",
    answer: "Trials disagree. In one, call centre staff in China did 13% more at home. In another, data entry workers in India did 18% less. In a Chinese trial with 1,612 staff, two days a week at home made no difference to performance. The work, the person and the number of days may all matter.",
    published: "2027-01-01", updated: "2027-01-02",
    numbers: [
      { wid: "W2161708711", value: "13% performance increase", what: "Call centre staff in China who volunteered, and were then chosen at random to work from home for nine months. Fewer of them quit, but for the same performance they were promoted less often." },
      { wid: "W4385521277", value: "18%", what: "How much less data entry workers in India did at home than in the office. Chance decided who worked where." },
      { wid: "W4399567465", value: "reduced quit rates by one-third", what: "Two days a week at home, in a trial with 1,612 employees of a Chinese technology company. Performance grades did not change." },
      { wid: "W4289449379", value: "productivity fell 8%–19%", what: "Over 10,000 skilled staff of an Indian technology company, before and during home working in the pandemic." },
    ],
    asked: [
      { q: "Is hybrid work a good middle way?", a: "One large trial supports it. At a Chinese technology company, two days a week at home made no difference to lines of code, or to performance grades and promotions over the next two years, and the rate of quitting fell by a third. A [second field experiment](W4391855417) also found no difference in performance ratings." },
      { q: "Why did productivity fall in some companies in the pandemic?", a: "At the Indian company, meetings and coordination took more time and uninterrupted hours shrank. In four Japanese manufacturing firms, poor home set-ups and trouble communicating were the main reasons given." },
      { q: "Do people judge their own productivity well?", a: "It is hard to know. Several studies here asked workers to rate themselves, while the hybrid trial used performance reviews and counts of computer code. In that trial, managers expected a loss of 2.6% beforehand and reported a gain of 1.0% afterwards." },
    ],
    discuss: [
      "In one trial, only people who had volunteered to work from home took part. How could that change the result?",
      "Working from home by choice and being sent home in a pandemic are different. Which matters for deciding what to do now?",
      "How would you measure productivity in a call centre, in a design team and in a school?",
      "A company sees no change in output but fewer people quitting. Is that a success?",
    ],
    sides: [
      { says: "Better, or no worse", papers: [
        { wid: "W2161708711", quote: "Home working led to a 13% performance increase, of which 9% was from working more minutes per shift (fewer breaks and sick days) and 4% from more calls per minute" },
        { wid: "W4399567465", quote: "These results indicate that a hybrid schedule with two days a week working from home does not damage performance." },
        { wid: "W7247693948", quote: "WFH reduces absenteeism and, conditional on working, raises productivity by 8%, primarily through reduced distractions." },
        { wid: "W2972558088", quote: "Remote working generally increased job performance, but the effect was greatest for mothers." },
        { wid: "W3128236495", quote: "most of the participants have felt that they have been getting more work done at home as compared to onsite locations" }] },
      { says: "Worse", papers: [
        { wid: "W4385521277", quote: "workers who prefer WFH are substantially less productive at home than the office (27% less compared to 13% less for workers who prefer the office)" },
        { wid: "W4289449379", quote: "Hours worked increased, output declined slightly, and productivity fell 8%–19%." },
        { wid: "W4200613994", quote: "workers who worked from home experienced productivity declines more than those who did not" },
        { wid: "W4313891292", quote: "The mean productivity at home has improved by more than 10 percentage points in the past year, although it is still approximately 20% lower than when working in the office." }] },
      { says: "Mixed, or too small to tell", papers: [
        { wid: "W4304701065", quote: "When work-from-home becomes mandatory and full-time, or external factors (i.e., COVID-19 pandemic) are at play, the overall impacts are less positive and can be detrimental to productivity and performance." },
        { wid: "W3033525051", quote: "No univariate differences in work-to-home conflict, work engagement or job performance were found over time." },
        { wid: "W3033525051", quote: "teleworkers reported lower stress, lower work-to-home conflict, higher work engagement and higher job performance on teleworking days compared to non-teleworking days" }] },
    ],
    also: [
      { title: "The Value of One Office Day a Month", year: 2026, url: "https://doi.org/10.3386/w35331", says: "In a trial with 248 customer service staff who worked at home all the time, one office day a month led to 7.8% more calls an hour afterwards, and a third fewer people left." },
      { wid: "W2119510391", says: "A 2007 review pooled 46 studies with 12,883 employees, from long before the pandemic. Working from home went with slightly better performance and no general harm to relationships at work. More than two and a half days a week did harm relationships with coworkers." },
      { wid: "W4399477177", says: "In a study of the pandemic, workers said they got at least as much done as before, on average, with large differences between people." },
    ],
    differ: [
      "Choice, chance or order. In the Chinese call centre people volunteered first. In the pandemic many people had to work from home, and the 2022 review found better results when it was not compulsory.",
      "Wanting to work from home is not the same as doing well there. In the Indian data entry trial, people who preferred home were faster to begin with, but lost more by working there: 27%, against 13% for those who preferred the office.",
      "Some days or every day. The large hybrid trial tested two days a week. The studies of the Indian technology company and of Japanese firms looked at the pandemic, when many people were at home all the time.",
      "Kind of work. Calls and typed entries are both easy to count, yet the call centre trial and the data entry trial point in opposite directions. So the kind of work does not explain everything. The staff of the Indian technology company were skilled professionals, and lost time to meetings and coordination.",
      "How productivity was measured. The hybrid trial and the study of the Indian technology company used company records. The study of four Japanese firms used surveys, and so did the one from Bangladesh, with only 100 people found through social media.",
      "Not all separate. The two Chinese trials, in 2014 and 2024 papers, were at the same company, the travel firm Ctrip, now called Trip.com. James Liang, its co-founder and chairman, co-wrote both papers. So did Nicholas Bloom. The authors of the hybrid trial say the company gave no funding.",
      "Learning. In the Indian data entry trial, a third of the gap came from quicker learning in the office. In Japan, productivity at home rose by more than 10 percentage points in a year, partly because people got better at it and partly because those it suited kept doing it.",
    ],
    unknown: [
      "Whether the hybrid result holds in other companies, countries and kinds of work.",
      "What fully remote work does over many years, now that it is a choice and not an emergency.",
      "What happens to new ideas and to training new staff. Most of the results quoted here are about output. In a [study of over 48,000 staff](W4400939154) at one firm, the quality of ideas fell during home working.",
    ],
    records: ["QTAQBQZW"],
  },
  {
    slug: "social-media-break-mental-health", library: "social-media-teen-mental-health",
    question: "Does taking a break from social media help your mental health?",
    answer: "A break from social media may help a little, but studies disagree. Of four 2025 reviews of experiments, two found small gains and two found no clear effect on average. In a large US experiment, six weeks without Facebook improved how people felt only very slightly. A 2026 paper with four studies found no benefit from daily limits.",
    published: "2027-01-01", updated: "2027-01-02",
    numbers: [
      { wid: "W2899535553", value: "143 undergraduates", what: "US students told to limit three apps to 10 minutes each a day, or not, for three weeks. The limited group felt less lonely and less depressed. Anxiety and fear of missing out fell in both groups." },
      { wid: "W4395011842", value: "220 youth aged 17–25 years", what: "Young people with emotional distress, in a three-week trial of one hour a day. Depression and anxiety fell more in the limited group." },
      { wid: "W2549950368", value: "1,095 participants", what: "People in Denmark who left Facebook for a week, or did not. Life satisfaction rose in those who left." },
      { wid: "W7238754392", value: "close to 95% of participants still failed to adhere", what: "Young adults in the last of the four 2026 studies, even with daily reminders to keep to their limit." },
    ],
    asked: [
      { q: "How long does a break need to be?", a: "Nobody knows yet. Most breaks in these studies lasted one to six weeks. A [re-analysis of one review](https://doi.org/10.1037/ppm0000574) suggests that breaks shorter than a week may make people feel worse, and longer ones slightly better. [Another review](https://doi.org/10.1038/s41598-025-90984-3) found that the length made no clear difference." },
      { q: "Is cutting down better than quitting?", a: "Perhaps. In a [2025 review](https://doi.org/10.3390/ejihpe15110222), cutting down helped with depression about twice as much as stopping, but that difference could be chance. Limits are also hard to keep to." },
      { q: "Could people feel better only because they expect to?", a: "It is possible. People in these studies knew whether they were cutting down, and most results come from their own answers. That makes it hard to rule out." },
    ],
    discuss: [
      "People in these trials know which group they are in. How could that change their answers?",
      "Most people did not keep to the limit in one study. Does that mean the idea failed, or the test did?",
      "Most of these studies tested students and young adults. Would you expect the same in 13-year-olds? Why?",
      "Plan a week-long test on yourself. What would you measure, and what could mislead you?",
    ],
    sides: [
      { says: "Cutting down helped, or went with feeling better", papers: [
        { wid: "W2899535553", quote: "The limited use group showed significant reductions in loneliness and depression over three weeks compared to the control group." },
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2549950368", quote: "taking a break from Facebook has positive effects on the two dimensions of well-being: our life satisfaction increases and our emotions become more positive" },
        { wid: "W4396501375", quote: "participants in the break condition reported higher body satisfaction and higher state self-esteem" },
        { wid: "W4416591153", quote: "reducing social media use for 1 week was associated with reductions in symptoms of depression, anxiety, and insomnia" }] },
      { says: "It did not help, or could not be repeated", papers: [
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" }] },
      { says: "A dispute about pooling the trials", papers: [
        { wid: "W4409639536", quote: "this article does not constitute a valid meta-analysis and should not be used to inform scientific, public, or legal debates on social media and adolescent mental health" }] },
    ],
    also: [
      { title: "The effects of social media abstinence on affective well-being and life satisfaction: a systematic review and meta-analysis", year: 2025, url: "https://doi.org/10.1038/s41598-025-90984-3", says: "Ten studies of stopping social media, with 4,674 people. On average there was no significant change in good mood, bad mood or life satisfaction, and the length of the break made no clear difference." },
      { title: "Reducing Social Media Use Decreases Depression Symptoms: A Meta-Analysis of Randomised Controlled Trials", year: 2025, url: "https://doi.org/10.3390/ejihpe15110222", says: "Ten trials with 1,491 people. Those who cut down or stopped had slightly fewer symptoms of depression (g = 0.25)." },
      { title: "Am I Happier Without You? Social Media Detox and Well-Being: A Meta-Analysis of Randomized Controlled Trials", year: 2025, url: "https://doi.org/10.3390/bs15030290", says: "Twenty trials. Breaks from social media had a small positive effect on well-being, which varied between cultures." },
      { title: "The Effect of Deactivating Facebook and Instagram on Users’ Emotional State", year: 2025, url: "https://doi.org/10.3386/w33697", says: "Two large US experiments before the 2020 election. Six weeks without Facebook improved an index of happiness, depression and anxiety by 0.06 of a standard deviation. For Instagram it was 0.04. Both are very small." },
      { title: "The Welfare Effects of Social Media", year: 2020, url: "https://doi.org/10.1257/aer.20190658", says: "In a US experiment, people who left Facebook for four weeks before the 2018 election reported better well-being. They also knew less about the news." },
      { title: "Do social media experiments prove a link with mental health: A methodological and meta-analytic review.", year: 2025, url: "https://doi.org/10.1037/ppm0000541", says: "This review of experiments found an average effect that could not be told apart from zero, with large differences between studies." },
      { title: "Social media reduction or abstinence interventions are providing mental health benefits—Reanalysis of a published meta-analysis.", year: 2025, url: "https://doi.org/10.1037/ppm0000574", says: "A re-analysis of the Ferguson review. Breaks shorter than a week went with worse mental health, and breaks of a week or longer with slightly better." },
      { wid: "W7251560120", says: "In a 2026 trial, 80 students in Saudi Arabia were split by chance. Those who halved their screen time outside study for two weeks reported less stress." },
    ],
    differ: [
      "Who took part. The trial of 220 people chose young people who were already distressed. Most of the others tested students or young adults in general. People who feel worse may have more to gain.",
      "Whether people did it. In the 2026 studies many people went over their limit, and in the last one close to 95% did. A limit that is not kept can’t show what less social media does.",
      "With or without a comparison group. In the 2025 detox study people chose whether to take the break, and nobody was assigned to carry on as usual. Its results are weaker evidence than a trial.",
      "What was asked of people. Stopping Facebook for a week is not the same as limiting three apps to 10 minutes each, or all social media on a phone to an hour.",
      "Why two of the 2025 reviews differ. [One](https://doi.org/10.1038/s41598-025-90984-3) counted only studies where people stopped completely, and looked at mood and life satisfaction. [The other](https://doi.org/10.3390/ejihpe15110222) also counted studies where people cut down, and looked at depression.",
      "Size. The [US experiments of 2020](https://doi.org/10.3386/w33697) were much larger than most of the others. They found very small gains. Small studies can overstate an effect by chance.",
      "The dispute. A [review by Christopher Ferguson](https://doi.org/10.1037/ppm0000541) pooled such experiments and concluded that they undermine the claim that less social media would help. The commentary quoted here says the review mixed things that don’t belong together. Our library does not hold the review itself, so we quote only its critics, Zachary Rausch and Jonathan Haidt.",
    ],
    unknown: [
      "Whether any benefit lasts after the break ends. In a [2025 trial](W4407842408) of cutting smartphone time to two hours a day, screen time was climbing back to its old level six weeks later.",
      "What a break does for children and younger teenagers. None of the trials quoted here focused on them.",
      "Who gains. In the Danish study, heavy users and people who envied others on Facebook gained more.",
    ],
    records: ["QGK5AKKN"],
  },
  {
    slug: "ageing-stereotypes-memory", library: "stereotype-threat",
    question: "Do negative stereotypes about ageing make memory worse?",
    answer: "Reminders of negative stereotypes about ageing can lower memory scores in experiments. Older people who are reminded that memory fails with age do somewhat worse, on average, on some memory tests given soon afterwards, a 2017 review found. The effect is small to medium. Studies disagree on why it happens, and none shows that stereotypes cause lasting memory loss.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2736458983", value: "d = 0.373", what: "Average drop in memory for events and word lists, pooled from 23 groups of older people." },
      { wid: "W2736458983", value: "d = 0.253", what: "Average drop in working memory, which holds things in mind for a moment. 15 groups." },
      { wid: "W2135485953", value: "d = .28", what: "Average drop across thinking and physical tasks. 82 results, 3,882 older people." },
      { wid: "W2119375441", value: "99 seniors", what: "Older people tested on recall, reaction time, grip, walking and more. Their performance did not drop." },
    ],
    asked: [
      { q: "Does it matter how the stereotype is brought up?", a: "Yes, in the reviews. A 2015 review found a larger effect from raising a stereotype than from stating facts about ageing. A 2017 review found that open reminders affected memory for events, and subtle ones affected working memory." },
      { q: "Could this affect a memory check at the doctor’s?", a: "Possibly. In a study of 80 healthy older people, 40% scored low enough on two short screening tests to be flagged after a reminder, against 10% when the threat was reduced. In another, of 72 people, only those who worried about dementia did worse, and not on memory." },
      { q: "Does a reminder always make memory less accurate?", a: "No. In one 2013 study, older people who were reminded of the stereotype remembered less, but also made fewer false memories. [Another study](W2208625136), from 2015, also found fewer false memories, but [a third](W2738528690) found more." },
    ],
    discuss: [
      "How might worrying about your memory make a memory test harder?",
      "Studies that find nothing are published less often. How could that affect the average effect in a review?",
      "One study found fewer false memories after a reminder and another found more. What differences between them would you look for?",
      "How would you give an older person a memory test without bringing the stereotype to mind?",
    ],
    sides: [
      { says: "Reminders lower performance", papers: [
        { wid: "W2480635747", quote: "Stereotype threat significantly impaired older adults' performance on both tests" },
        { wid: "W2736458983", quote: "Analyses revealed a reliable effect of ST on both older adults' episodic (d = 0.373) and working memory performance (d = 0.253)." },
        { wid: "W2135485953", quote: "The analysis revealed a significant small-to-medium effect of ABST (d = .28) and important moderators of the effect size." },
        { wid: "W2150356148", quote: "stereotype threat consumes working memory resources in older adults" },
        { wid: "W2066640426", quote: "the threat specifically increased false memory rates, particularly for neutral items compared to positive and negative ones" }] },
      { says: "No drop, a mixed result, or only in some people and tasks", papers: [
        { wid: "W2774763685", quote: "stereotype threat (high vs. low threat) did not affect the dependent variables" },
        { wid: "W2119375441", quote: "While seniors were affected by the stereotype intervention, they suffered no performance decrements on the main dependent measures." },
        { wid: "W2602986045", quote: "However, ST had no effect on memory and attention performance." },
        { wid: "W2007861205", quote: "stereotype threat can decrease older adults' false memories, albeit at the cost of fewer veridical memories, as well" }] },
      { says: "A different explanation in older people", papers: [
        { wid: "W2575548340", quote: "stereotype threat does not seem to reduce older adults' executive-control resources" },
        { wid: "W2132411735", quote: "Age differences emerged when examining the availability of working memory resources under threat, with young adults showing decrements, whereas older adults did not." }] },
    ],
    also: [
      { wid: "W7172527050", says: "In a 2026 experiment, older people who were reminded of the stereotype spent more time studying to reach the same level as the others." },
      { wid: "W2788779423", says: "In two 2018 experiments, the reminder made older people worse at choosing and at using the better way of memorising." },
    ],
    differ: [
      "Why it happens. One account says that worry takes up working memory. Another says that older people become careful: they try to avoid mistakes, which makes them slower and makes them recall less. The studies quoted here support both.",
      "Which test. In the 2017 review the effect was clear for recalling things freely and straight away, but not for recognising them or after a delay.",
      "How the stereotype was brought up. Some studies tell people outright that memory falls with age. Others only hint at it, and the 2017 review found that this changes the result. The 2015 review found that stereotypes do more than facts.",
      "Size. The single studies are small where their size is given, with about 70 to 100 people. The reviews pool many of them, including some that were never published.",
      "Who took part. One study found effects only in people who were fairly or very worried about getting Alzheimer’s disease.",
    ],
    unknown: [
      "Whether brief reminders in an experiment say much about living with such stereotypes for years.",
      "Whether the average effect would hold in a large study with its plan fixed in advance. None of the papers quoted here says that it was one.",
      "Why some older people are not affected.",
    ],
    records: ["Q6EHLLR7", "QWTOQ7XU", "QII65DRP"],
  },
  {
    slug: "do-ai-chatbots-know-when-they-are-wrong", library: "llm-calibration",
    question: "Do AI chatbots know when they are wrong?",
    answer: "AI chatbots do not reliably know when they are wrong. Tests of the language models behind them find that they are often too sure. In one test, ranges meant to hold the right answer 99% of the time held it 65% of the time. Larger models do better in some tests, and researchers have methods that catch some errors.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W4400047099", value: "at least 58% of the time", what: "How often ChatGPT 4 and other public models gave answers that did not match the legal facts, in a 2024 study." },
      { wid: "W7166176728", value: "worst: 0.127", what: "Average gap between how sure the worst of six models said it was and how often it was right, on medical questions. For the best it was 0.06. Zero would be perfect." },
      { wid: "W4406603696", value: "57 subjects and seven LLMs", what: "Models grew more sure when they reasoned first, and more so when their answer was wrong." },
      { wid: "W4389518784", value: "19.5% user queries", what: "Share of questions where ChatGPT made up something that could not be checked, in a 2023 test on chosen topics." },
    ],
    asked: [
      { q: "Should you trust a chatbot that sounds sure?", a: "Sounding sure is a poor guide. In experiments, people tended to overestimate how accurate the answers were, and longer explanations made them more confident even when the answers were no better." },
      { q: "Can chatbots be taught to say “I don’t know”?", a: "To some degree. A 2023 study trained models to decline questions beyond what they had learned, and they got better at it, also on new kinds of questions. That was in tests, not in daily use." },
      { q: "Why do chatbots make things up?", a: "One 2024 paper argues from mathematics that some of it is built in: a model that predicts text well must sometimes invent facts that appeared only once in its training. It says that later training may reduce this, and that the argument does not cover facts that appear more than once." },
    ],
    discuss: [
      "What is the difference between being right and knowing how likely you are to be right?",
      "Why might a longer explanation make people trust an answer more?",
      "These models change quickly. How long does a test of one model stay useful?",
      "If a chatbot said “I am 70% sure”, how could you check whether that number means anything?",
    ],
    sides: [
      { says: "Too sure of themselves, or bad at spotting their own errors", papers: [
        { wid: "W4400047099", quote: "LLMs hallucinate at least 58% of the time, struggle to predict their own hallucinations, and often uncritically accept users’ incorrect legal assumptions" },
        { wid: "W4415914353", quote: "LLMs exhibit overconfidence" },
        { wid: "W4406603696", quote: "models are systematically more confident when providing reasoning before answering, and that this confidence increase is larger when the selected answer is incorrect than when it is correct" },
        { wid: "W4290994954", quote: "We find that these models are poorly calibrated, yet we show that likelihood of correctness can accurately be predicted." },
        { wid: "W4389518784", quote: "existing LLMs face great challenges in recognizing the hallucinations in texts" }] },
      { says: "It can be measured, and made better", papers: [
        { wid: "W4281690148", quote: "model performance and calibration both improve with scale, but are poor in absolute terms" },
        { wid: "W7166176728", quote: "larger models exhibit improved \"self-knowledge\", but uneven overconfidence persists" },
        { wid: "W4388787841", quote: "R-Tuning effectively improves a model's ability to answer known questions and refrain from answering unknown questions" },
        { wid: "W4399803256", quote: "By detecting when a prompt is likely to produce a confabulation, our method helps users understand when they must take extra care with LLMs" }] },
      { says: "Some errors may be built in", papers: [
        { wid: "W4399521940", quote: "hallucinations must occur at a certain rate for language models that satisfy a statistical calibration condition appropriate for generative language models" }] },
      { says: "People misjudge them too", papers: [
        { wid: "W4406679533", quote: "users tend to overestimate the accuracy of LLM responses when provided with default explanations" }] },
    ],
    also: [
      { title: "Language Models (Mostly) Know What They Know", year: 2022, url: "https://doi.org/10.48550/arxiv.2207.05221", says: "This study found that larger models judge fairly well how likely they are to be right on multiple choice and true-or-false questions, if the questions are put in the right format. They did worse at predicting this on new kinds of tasks." },
    ],
    differ: [
      "What “sure” means. Some studies read the model’s own inner probabilities. Others ask it to say how sure it is, or look at the wording of its answer. These can give different answers: in a [2024 medical study](W4399423107), comparing several answers from a model worked better than asking how sure it was.",
      "Which model and when. The papers run from 2022 to 2026 and test different models. The 2022 paper on poor calibration is about older chat systems. A result for one may not hold for the next.",
      "Which questions. Estimating numbers, medical multiple choice and open questions are different tasks. In the medical test, the gap was about three times as large in the worst field as in the best.",
      "A claim from mathematics and a test are different kinds of evidence. The 2024 paper on built-in errors proves something about an idealised model. It does not measure a product.",
      "Two of the papers quoted here, the 99% test and the study on saying “I don’t know”, are recorded in our library as preprints, which may not have been through a journal’s review.",
    ],
    unknown: [
      "Whether warnings about uncertainty help people in daily use. In experiments, explanations that matched the model’s own confidence helped people judge the answers better.",
      "How well today’s chatbots do. Tests are often out of date by the time they are published.",
      "Whether a method that catches errors on test questions catches the ones that matter most, such as in medicine or law.",
    ],
    records: ["QSQL4V47", "QU2HKWRG", "QQ47S6RM"],
  },
  {
    slug: "does-sugar-boost-willpower", library: "ego-depletion",
    question: "Does sugar boost willpower?",
    answer: "Probably not as fuel. A well-known 2007 paper reported that self-control uses up blood sugar and that a sugary drink restores it. A 2014 test with 70 people found no effect of sugar, and two 2016 reviews found the evidence weak or against the idea. Rinsing the mouth with a sugary drink helped in some experiments but not others.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2134461388", value: "70 participants", what: "People in a 2014 experiment who drank sugar or an artificial sweetener between two self-control tasks. Sugar made no difference." },
      { wid: "W2006674698", value: "five experiments", what: "In a 2012 paper that used a sugary mouth rinse. People who were tired from a task did better after the rinse. People who were not tired did not." },
      { wid: "W2000625275", value: "four studies", what: "In a 2014 paper that looked for the tiring effect itself, without sugar, and found no evidence of it." },
    ],
    asked: [
      { q: "Does the brain run out of sugar when you use self-control?", a: "There is little sign of it. A 2007 paper reported that blood sugar fell after self-control tasks. A [2012 study](https://doi.org/10.1177/0956797612439069) with highly precise measurements found that self-control did not use up more sugar. A 2011 paper argues that the brain has enough, and shares it out by what matters to the person." },
      { q: "Why would a mouth rinse work if nobody swallows it?", a: "The authors of the 2012 mouth-rinse paper think sugar in the mouth acts on the brain directly, as a signal and not as fuel. A [2016 review](https://doi.org/10.1016/j.appet.2016.07.021) found an effect of rinsing too, but with what it calls alarming signs that studies without an effect are missing." },
      { q: "Should I eat something sweet before a hard task?", a: "The studies here do not settle it. They are laboratory tests, not tests of work, study or diets." },
    ],
    discuss: [
      "The 2007 paper measured blood sugar and behaviour. What else could explain why people did better after a sugary drink?",
      "Why do researchers give the other group a drink with an artificial sweetener, and not water?",
      "If a mouth rinse works without swallowing, what does that say about sugar as fuel?",
      "The theory needs willpower to get tired in the first place. What happens to the sugar question if that effect is very small?",
    ],
    sides: [
      { says: "Self-control runs on sugar", papers: [
        { wid: "W2146569853", quote: "initial acts of self-control impaired performance on subsequent self-control tasks, but consuming a glucose drink eliminated these impairments" },
        { wid: "W2108897328", quote: "Blood glucose is an important component of the energy." }] },
      { says: "It does not, or sugar makes no difference", papers: [
        { wid: "W2134461388", quote: "Results suggest that sugar consumption does not counteract ego depletion even when dissimilar self-control tasks are used." },
        { wid: "W2152858830", quote: "It is argued here that the brain has both sufficient resources and resource delivery mechanisms with which to support self-control but that these resources are allocated in accordance with personal priorities." }] },
      { says: "Sugar may help, but as a signal and not as fuel", papers: [
        { wid: "W2006674698", quote: "Results are consistent with a neural rather than metabolic mechanism for the effect of glucose supplementation on self-control." },
        { wid: "W2337881178", quote: "I suggest that glucose restores self-control not because it is a resource on which it relies, but because it serves as a signal of environment quality." }] },
    ],
    also: [
      { title: "The Bitter Truth About Sugar and Willpower", year: 2016, url: "https://doi.org/10.1177/0956797616654911", says: "A check of the published experiments on sugar and self-control. Even the studies with positive results carry weak evidence, and the authors advise drawing no conclusion yet." },
      { title: "Testing the role of glucose in self-control: A meta-analysis", year: 2016, url: "https://doi.org/10.1016/j.appet.2016.07.021", says: "A review that tested three predictions of the sugar theory and found support for none of them." },
      { title: "Beliefs about willpower determine the impact of glucose on self-control", year: 2013, url: "https://doi.org/10.1073/pnas.1313475110", says: "Sugar helped people who believe willpower is limited. It did nothing for people who believe it is not." },
      { title: "Motivational Versus Metabolic Effects of Carbohydrates on Self-Control", year: 2012, url: "https://doi.org/10.1177/0956797612439069", says: "Self-control did not use up more sugar. Rinsing the mouth with a sugary drink helped at once, without raising blood sugar." },
      { wid: "W2000625275", says: "Four experiments in 2014 tested whether one self-control task weakens the next, and found no evidence that it does." },
      { title: "Sweet delusion. Glucose drinks fail to counteract ego depletion", year: 2014, url: "https://doi.org/10.1016/j.appet.2013.12.020", says: "Two experiments, with 70 and 115 people. Neither a sugary drink nor a sugary rinse helped." },
      { title: "No effects of ingesting or rinsing sucrose on depleted self-control performance", year: 2016, url: "https://doi.org/10.1016/j.physbeh.2015.11.019", says: "40 adults aged 50 to 65. Neither swallowing nor rinsing sugar had a clear effect." },
    ],
    differ: [
      "What they tested. Some papers measured blood sugar, some gave people a drink, and some only had them rinse their mouths. A rinse that works speaks against sugar as fuel, because nothing is swallowed.",
      "Experiments against arguments. The 2011 and 2016 papers quoted here mostly reason from other people’s results. They are not new experiments.",
      "Size. The 2014 test had 70 people. That is enough to see a large effect and too few to rule out a small one.",
      "Missing results. Both 2016 reviews warn that studies without an effect may be missing, one of them for mouth rinses. That would make the older results look stronger than they are.",
    ],
    unknown: [
      "Whether willpower gets tired at all in short tasks. Large projects found effects close to zero, and if there is little to restore, sugar has little to do.",
      "Whether the mouth-rinse effect would hold up in a large study with its plan fixed in advance. None is quoted here.",
    ],
    records: ["QNJTRP42", "QEWSGKVI"],
  },
  {
    slug: "alcohol-breast-cancer", library: "moderate-drinking-health",
    question: "Does moderate drinking raise the risk of breast cancer?",
    answer: "Most large studies say yes, by a small amount, and the WHO’s cancer agency lists alcohol as a cause. Among 105,986 US nurses, those who had three to six drinks a week had 15% more breast cancer than those who drank none. Genetic studies have not confirmed the link. Two older studies saw no rise at low levels.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2062112003", value: "relative risk, 1.15", what: "Breast cancer in US nurses who had 5 to 9.9 g of alcohol a day, about 3 to 6 drinks a week: 15% more than in those who drank none." },
      { wid: "W1840074598", value: "1.23 (95% CI: 1.06-1.42)", what: "Breast cancer after the menopause. The same amount, 5 to 9.9 g a day, among 85,089 women of five ethnic groups in Hawaii and California: 23% more than in non-drinkers." },
      { wid: "W1852691788", value: "relative risk 1.13", what: "Cancers known to be related to alcohol in US women who had 5 to 14.9 g a day. Breast cancer drove the figure." },
      { wid: "W2170684582", value: "120 incident breast cancer cases", what: "The size of a Dutch study from 1989 that saw no rise with moderate drinking. The US studies above counted thousands." },
    ],
    asked: [
      { q: "Is one drink a day enough to raise the risk?", a: "Several large studies suggest a small rise. A [2024 review](https://doi.org/10.1111/acer.15493) of studies that followed women over time put it at about 10% for one standard drink of 10 g a day, and about 5% for half a drink. Such figures compare groups of women. They do not say what will happen to one person." },
      { q: "Does it matter whether it is wine, beer or spirits?", a: "The papers here give no clear answer. A 2004 study found the same pattern for every type in pre-menopausal women. In women over 70 it linked more than six drinks a week of spirits with more breast cancer." },
      { q: "Do genetic studies agree?", a: "Not so far. Studies from [2020](https://doi.org/10.1016/j.cancergen.2020.06.001) and [2022](https://doi.org/10.1007/s10654-022-00886-1) used genes that go with drinking more and found no clear link with breast cancer. Their ranges were wide enough to hide a small effect. The 2022 study did find a link with problem drinking." },
    ],
    discuss: [
      "A 15% rise sounds large. What else would you need to know to tell how much it matters for one person?",
      "Women who drink may differ from women who don’t. Which differences could affect breast cancer, and how would a study allow for them?",
      "One study has 120 cases and another has 7,690. How should that change the weight you give them?",
      "Genetic studies and studies that ask people about drinking do not agree. What could explain that?",
    ],
    sides: [
      { says: "Even moderate drinking goes with more breast cancer", papers: [
        { wid: "W2062112003", quote: "Low levels of alcohol consumption were associated with a small increase in breast cancer risk, with the most consistent measure being cumulative alcohol intake throughout adult life." },
        { wid: "W1840074598", quote: "This prospective study supports previous findings that light to moderate alcohol consumption increases breast cancer risk" },
        { wid: "W2082765985", quote: "The findings from this prospective study suggest that moderate alcohol consumption increases breast cancer risk." },
        { wid: "W2037916633", quote: "suggest that moderate alcohol consumption is associated with an elevation in the risk of breast cancer of 50 to 100 percent" },
        { wid: "W1852691788", quote: "for women who have never smoked, risk of alcohol related cancers (mainly breast cancer) increases even within the range of up to one alcoholic drink a day" },
        { wid: "W2343964087", quote: "All levels of evidence showed a risk relationship between alcohol consumption and the risk of breast cancer, even at low levels of consumption." }] },
      { says: "No rise with moderate drinking, only with more", papers: [
        { wid: "W2170684582", quote: "the results suggest that moderate drinking does not increase risk" },
        { wid: "W2066004477", quote: "there were no differences in risk in the lower-intake categories" }] },
    ],
    also: [
      { title: "Carcinogenicity of alcoholic beverages", year: 2007, url: "https://doi.org/10.1016/S1470-2045(07)70099-2", says: "The report of the WHO’s cancer agency, the IARC. Its working group counted breast cancer in women among the cancers that alcohol causes." },
      { title: "Review of Evidence on Alcohol and Health", year: 2025, url: "https://doi.org/10.17226/28582", says: "A report by the US National Academies. It concluded, with moderate certainty, that moderate drinking goes with more breast cancer than never drinking." },
      { title: "Alcoholic beverage consumption and female breast cancer risk: A systematic review and meta-analysis of prospective cohort studies", year: 2024, url: "https://doi.org/10.1111/acer.15493", says: "Breast cancer was 5% more common with half a standard drink a day, 10% with one, 18% with two and 22% with three, compared with not drinking." },
      { title: "Alcohol, tobacco and breast cancer: collaborative reanalysis of individual data from 53 epidemiological studies, including 58,515 women with breast cancer and 95,067 women without the disease", year: 2002, url: "https://doi.org/10.1038/sj.bjc.6600596", says: "The risk rose by 7.1% for each extra 10 g of alcohol a day, about one drink." },
      { title: "Alcohol consumption and risk of breast and ovarian cancer: A Mendelian randomization study", year: 2020, url: "https://doi.org/10.1016/j.cancergen.2020.06.001", says: "A genetic study with 122,977 breast cancer cases. It found no evidence that drinking causes breast cancer." },
      { title: "Alcohol consumption, blood DNA methylation and breast cancer: a Mendelian randomisation study", year: 2022, url: "https://doi.org/10.1007/s10654-022-00886-1", says: "Its review of earlier studies found 4% more risk for each 10 g a day. Its genetic test found no clear link with drinks per week, but one with problem drinking." },
      { wid: "W2139046295", says: "A 2005 study found the strongest link in women whose genes make them break down alcohol fast. The groups’ ranges overlap, so this could be chance." },
      { title: "Alcohol consumption and risk of cancer: a Mendelian randomization analysis of four biobanks and consortium data", year: 2025, url: "https://doi.org/10.1186/s12916-025-04543-8", says: "A newer genetic study. It found no clear link with breast cancer, and its authors say genetic studies have limits of their own." },
    ],
    differ: [
      "Size. The Dutch study of 1989 had 120 women with breast cancer. The US nurses’ study had 7,690. A rise of 15% is too small to see in a study of a few hundred people.",
      "What counts as moderate. The 2004 study saw a higher risk in pre-menopausal women only above 27 drinks a week, but it compared them with light drinkers and had just 76 cases. The nurses’ study saw one from about 3 to 6 drinks a week.",
      "How the question was asked. The nurses reported their drinking up to nine times over 28 years. The 1989 study asked women who already had breast cancer to look back, which depends on memory.",
      "Overlap. Two of the papers that find a rise use some of the same US nurses, so they are not fully separate findings.",
      "Genes against questionnaires. Studies that ask people about drinking find a small rise. Genetic studies find no clear one, but their ranges include rises of about 20%.",
    ],
    unknown: [
      "How much light drinking adds. The WHO’s cancer agency counts alcohol as a cause, but women were not told how much to drink in any study quoted here.",
      "Whether the pattern matters. The nurses’ study linked binge drinking with more risk, whatever the total amount. The 2015 paper found no extra risk from it for cancer overall.",
    ],
    records: ["QQUT4YOR", "QKYX5FWT"],
  },
  {
    slug: "alcohol-stroke-risk", library: "moderate-drinking-health",
    question: "Does moderate drinking prevent strokes?",
    answer: "Probably not, but it is disputed. Many studies that ask people about drinking find fewer strokes in light drinkers: 17% fewer in a 2003 review. But a study in China that also used genes found that men’s stroke risk rises steadily with alcohol, and called the apparent protection largely non-causal. Most studies link heavy drinking with more strokes.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2045642258", value: "0.83 (95%, CI, 0.75-0.91)", what: "All strokes in people who had under 12 g of alcohol a day, about one drink, in a 2003 review: 17% fewer than in people who did not drink." },
      { wid: "W2045642258", value: "1.64 (95% confidence interval [CI], 1.39-1.93)", what: "All strokes with more than 60 g a day, in the same review: 64% more." },
      { wid: "W2928401928", value: "512 715 adults", what: "People in the Chinese study; 161,498 had their genes tested. Men who drank lightly had fewer strokes by their own reports, but not by their genes." },
      { wid: "W2928401928", value: "1·27, 1·13-1·43", what: "Ischaemic stroke, caused by a blocked vessel, for each extra 280 g a week predicted from men’s genes: 27% more." },
    ],
    asked: [
      { q: "Why might light drinkers only look healthier?", a: "People who do not drink may have stopped because they were ill, and light drinkers may be better off in other ways. A 2022 Korean study that found 12% fewer ischaemic strokes in steady light drinkers says the link may not be causal, because sick people may avoid alcohol." },
      { q: "Are all kinds of stroke affected in the same way?", a: "No. Most strokes come from a blocked vessel, and some from a bleed. In the 2003 review, light drinking went with fewer strokes from blocked vessels, while bleeds rose steadily with alcohol. In the Chinese genetic results, both rose with alcohol, and bleeds rose more." },
      { q: "Does cutting down help heavy drinkers?", a: "It may. In the Korean study, people who went from heavy to light drinking had 17% fewer ischaemic strokes. They chose to cut down themselves, so other changes may have played a part." },
    ],
    discuss: [
      "In the Chinese study, questions and genes gave different answers about light drinking. Which do you trust more, and why?",
      "Non-drinkers can be people who never drank or people who stopped. How could mixing them change a result?",
      "Almost no women in the Chinese study drank. How did that help the researchers?",
      "A study finds a pattern and its authors say it may not be causal. How should a newspaper report it?",
    ],
    sides: [
      { says: "Light or moderate drinkers have fewer strokes", papers: [
        { wid: "W2045642258", quote: "light or moderate alcohol consumption may be protective against total and ischemic stroke" },
        { wid: "W2087625744", quote: "Moderate alcohol consumption is associated with decreased risk of IS in a multiethnic population." },
        { wid: "W1996980553", quote: "Light-to-moderate alcohol consumption was associated with a lower risk of total stroke." },
        { wid: "W2338441777", quote: "Light-to-moderate alcohol consumption reduced the overall risk of stroke and the risk of ischemic stroke in men." },
        { wid: "W4224225133", quote: "Light-to-moderate alcohol consumption is associated with a decreased risk of ischemic stroke, although it might be not causal and could be impacted by sick people abstaining from drinking." }] },
      { says: "No protection, or a higher risk", papers: [
        { wid: "W2928401928", quote: "Genetic epidemiology shows that the apparently protective effects of moderate alcohol intake against stroke are largely non-causal." },
        { wid: "W2086766648", quote: "Compared with abstainers, light drinkers had a multivariate-adjusted relative risk of 0.99 (95% CI, 0.72 to 1.37), moderate drinkers had a multivariate-adjusted relative risk of 1.26 (CI, 0.90 to 1.76)" },
        { wid: "W2030806955", quote: "When compared with nondrinkers, however, the risk of hemorrhagic stroke more than doubled for light drinkers and nearly tripled for those considered to be heavy drinkers." }] },
    ],
    also: [
      { wid: "W2787107952", says: "A 2018 analysis of 599,912 current drinkers found 14% more strokes for each extra 100 g of alcohol a week, with no clear safe level." },
      { title: "Alcohol Intake as a Risk Factor for Acute Stroke: The INTERSTROKE Study", year: 2023, url: "https://doi.org/10.1212/WNL.0000000000201388", says: "12,913 people who had a stroke were compared with 12,935 who had not. Current drinking went with 14% higher odds of a stroke, and with 50% higher odds of a bleed in the brain. Low intake had no clear link overall, and results differed by region." },
      { title: "Alcohol Consumption and Cardiovascular Disease", year: 2020, url: "https://doi.org/10.1161/CIRCGEN.119.002814", says: "A genetic study. People whose genes go with drinking more had more strokes." },
      { title: "Differing association of alcohol consumption with different stroke types: a systematic review and meta-analysis", year: 2016, url: "https://doi.org/10.1186/s12916-016-0721-4", says: "A review of 27 studies. Up to two drinks a day went with 8% to 10% fewer ischaemic strokes, and more than four a day with 14% more." },
      { wid: "W2080524419", says: "In a 2010 study of 390 patients, the risk of a stroke was 2.3 times as high in the hour after a drink." },
      { wid: "W4411157681", says: "A 2025 statement from the American Heart Association. It says one or two drinks a day carry no risk of stroke or possibly a lower one, and three or more a day go with worse outcomes." },
    ],
    differ: [
      "How drinking was measured. Most studies asked people. The Chinese study also used two gene variants that make drinking unpleasant for some people. Genes are set before birth, so illness later in life cannot change them.",
      "Who counts as a non-drinker. Some studies mix people who never drank with people who stopped. If some stopped because they were ill, drinkers look healthier by comparison. The Northern Manhattan study found much the same when it compared drinkers with people who never drank.",
      "Which stroke. A study of men in Honolulu found no link with strokes from blocked vessels and a strong one with bleeds. A single figure for all strokes can hide that.",
      "Who was studied. The Chinese genetic result is for men, because few women there drink. The 2012 US study followed 83,578 women, but it relied on what they said they drank.",
    ],
    unknown: [
      "Whether the genetic result holds outside east Asia. The two gene variants it relies on are far more common there. A genetic study from 2020, mostly in people of European descent, also linked more drinking with more strokes.",
      "Whether women differ. In one large US study, strokes did not rise even at 30 to 45 g a day, but few women drank that much.",
    ],
    records: ["QHYGUGF5", "QCQAE2OB"],
  },
  {
    slug: "salt-heart-disease", library: "diet-and-mortality",
    question: "Does eating less salt protect the heart?",
    answer: "Eating less salt lowers blood pressure, and a 2013 review linked high intake with more strokes and deaths from heart disease. Whether very low intake is better is disputed: some studies see more deaths at both ends. In a large Chinese trial in people at high risk, a salt substitute with less sodium cut strokes by 14%.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2167945952", value: "risk ratio 1.24", what: "Strokes in adults who ate more sodium, against those who ate less, in a 2013 review: 24% more." },
      { wid: "W2167945952", value: "1.32, 1.13 to 1.53", what: "Deaths from coronary heart disease, in the same review: 32% more with more sodium. The review found no clear link with deaths from any cause." },
      { wid: "W2125436925", value: "1.65 million", what: "Deaths from heart and blood-vessel disease in 2010 put down to sodium above 2.0 g a day, worldwide. This is a model, not a count." },
      { wid: "W2067949126", value: "217 deaths", what: "In a Finnish study of 2,807 adults with type 1 diabetes. Survival was worst in people with the highest and the lowest sodium." },
    ],
    asked: [
      { q: "Has a trial shown that less salt prevents heart disease?", a: "For salt substitutes, yes, in China. A [2021 trial](https://doi.org/10.1056/NEJMoa2105675) in 600 Chinese villages gave half of them salt with a quarter of the sodium chloride replaced by potassium chloride. Strokes, major heart events and deaths were all lower. An earlier [2014 review](https://doi.org/10.1002/14651858.CD009217.pub3) of eight trials of salt advice or substitutes found no clear effect on deaths." },
      { q: "Can you eat too little salt?", a: "It is disputed. A Finnish study of people with type 1 diabetes, and a [2016 analysis](https://doi.org/10.1016/S0140-6736%2816%2930467-6) of 133,118 people, found more risk at low levels too. Both judged people’s intake from urine. People who are ill may eat less, which can make a low intake look harmful." },
      { q: "Is a salt substitute safe for everyone?", a: "Not for everyone. The extra potassium can be dangerous for people with kidney disease, and a [2026 review](https://doi.org/10.1186/s12916-026-04635-z) says doctors should check for that before they recommend one." },
    ],
    discuss: [
      "Why is it so hard to measure how much salt a person eats?",
      "One kind of study finds harm at low intake and another does not. What could make sick people look like low-salt eaters?",
      "The Chinese trial changed both sodium and potassium. What can it tell us about sodium alone?",
      "A model says 1.65 million deaths are due to salt. Which assumptions would you want to see?",
    ],
    sides: [
      { says: "Less salt goes with fewer strokes or deaths", papers: [
        { wid: "W2167945952", quote: "Lower sodium intake is also associated with a reduced risk of stroke and fatal coronary heart disease in adults. The totality of evidence suggests that most people will likely benefit from reducing sodium intake." },
        { wid: "W2169859718", quote: "After multivariable adjustment, higher sodium intake was associated with increased all-cause mortality (hazard ratio [HR], 1.20; 95% confidence interval [CI], 1.03-1.41 per 1000 mg/d)" },
        { wid: "W1989332101", quote: "high sodium intake is strongly and independently associated with an increased risk of cardiovascular disease and all-cause mortality in overweight persons" },
        { wid: "W2125436925", quote: "1.65 million deaths from cardiovascular causes that occurred in 2010 were attributed to sodium consumption above a reference level of 2.0 g per day" }] },
      { says: "The benefit is not clear, or low intake looks risky too", papers: [
        { wid: "W2067949126", quote: "individuals with the highest daily urinary sodium excretion, as well as the lowest excretion, had reduced survival" },
        { wid: "W2439882308", quote: "There is an association between increased sodium intake and cardiovascular risk, but reducing dietary sodium has not consistently shown a reduction in cardiovascular risk." },
        { wid: "W7220864522", quote: "no significant associations between sodium intake and CVD mortality were observed across CVH strata" }] },
    ],
    also: [
      { title: "Effect of Salt Substitution on Cardiovascular Events and Death", year: 2021, url: "https://doi.org/10.1056/NEJMoa2105675", says: "A trial with 20,995 people in rural China who had had a stroke or were older with high blood pressure. With a salt substitute, strokes were 14% lower and major heart and vessel events 13% lower." },
      { title: "24-Hour Urinary Sodium and Potassium Excretion and Cardiovascular Risk", year: 2022, url: "https://doi.org/10.1056/NEJMoa2109794", says: "Six studies that collected urine for 24 hours at least twice, a more exact method. Each extra gram of sodium a day went with 18% more heart and vessel events." },
      { title: "Associations of urinary sodium excretion with cardiovascular events in individuals with and without hypertension: a pooled analysis of data from four studies", year: 2016, url: "https://doi.org/10.1016/S0140-6736(16)30467-6", says: "133,118 people. High sodium went with more events only in people with high blood pressure. Low sodium went with more events in everyone." },
      { title: "Urinary sodium excretion, blood pressure, cardiovascular disease, and mortality: a community-level prospective epidemiological cohort study", year: 2018, url: "https://doi.org/10.1016/S0140-6736(18)31376-X", says: "Communities in 18 countries. Sodium went with more heart disease and strokes only where people had more than 5 g a day." },
      { title: "Reduced dietary salt for the prevention of cardiovascular disease", year: 2014, url: "https://doi.org/10.1002/14651858.CD009217.pub3", says: "A review of eight trials that lasted at least six months. It found no clear effect on deaths, and weak evidence of fewer heart and vessel events." },
      { title: "Effects of salt substitutes on clinical outcomes: a systematic review and meta-analysis", year: 2022, url: "https://doi.org/10.1136/heartjnl-2022-321332", says: "Salt substitutes went with 11% fewer deaths and 11% fewer heart and vessel events." },
      { wid: "W2528889533", says: "Several full-day urine samples per person, and a median of 24 years of follow-up. Deaths rose steadily with sodium, with no sign of harm at low intake. The group told to cut salt had 15% fewer deaths, which could be chance." },
      { title: "Salt substitution and salt-supply restriction for lowering blood pressure in elderly care facilities: a cluster-randomized trial", year: 2023, url: "https://doi.org/10.1038/s41591-023-02286-8", says: "48 care homes in China. A salt substitute went with 40% fewer heart and vessel events, but no clear change in deaths. Supplying less salt changed nothing." },
    ],
    differ: [
      "How salt was measured. Studies that collect all the urine of a day, more than once, find a steady rise in risk with sodium. Studies that estimate it from one morning sample tend to find risk at both ends.",
      "Illness can come first. People who are already ill may eat less, so low intake can look harmful when it is not the cause. Studies differ in how well they allow for this.",
      "Who was studied. The Finnish study looked at people with type 1 diabetes, and its authors say their results do not show cause. The 1999 US study found a link only in people who were overweight.",
      "Sodium or potassium. Salt substitutes lower one and raise the other. The Chinese trial cannot say how much each did.",
      "Advice against a swap. In the 2014 review, advice to eat less salt lowered blood pressure only a little in people without high blood pressure. Changing the salt itself, as in the Chinese trial, needs less effort from people.",
    ],
    unknown: [
      "Whether a salt substitute would prevent as many strokes elsewhere. The 2026 review says the evidence on deaths and heart events comes mostly from the one Chinese trial, in people who add a lot of salt at home.",
      "How low is low enough. The papers do not agree on a level below which there is no further gain.",
    ],
    records: ["Q3QTN5V2"],
  },
  {
    slug: "do-vegetarians-live-longer", library: "diet-and-mortality",
    question: "Do vegetarians live longer?",
    answer: "The evidence is mixed. Among 73,308 US Adventists, vegetarians (some ate fish or a little meat) were 12% less likely to die in about six years. Large studies in the UK and Australia found no clear difference in deaths overall. Vegetarians do tend to have less heart disease, and the quality of a plant-based diet seems to matter.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2154622069", value: "0.88 (95% CI, 0.80-0.97)", what: "Deaths in vegetarians against non-vegetarians in a US study of Adventists: 12% fewer." },
      { wid: "W2149382422", value: "[rate ratio (RR), 1.10; 95% CI, 0.89-1.36]", what: "Deaths in German vegetarians against health-conscious people who ate some meat, over 21 years. No clear difference." },
      { wid: "W2256129474", value: "RR 0.75; 95% CI, 0.68 to 0.82", what: "Coronary heart disease in vegetarians, in a 2017 review: 25% less. The review found no clear difference in deaths overall." },
      { wid: "W2968478820", value: "1.12 (95% CI, 1.07-1.18)", what: "Deaths in US health workers whose diet moved most towards less healthy plant foods, such as sweet drinks and refined grains: 12% more." },
    ],
    asked: [
      { q: "Is a vegetarian diet better for the heart?", a: "It often looks that way. A 2017 review found 25% less coronary heart disease in vegetarians. But a [UK study](https://doi.org/10.1136/bmj.l4897) of 48,188 people that found less heart disease also found 20% more strokes in vegetarians. A [2023 review](https://doi.org/10.1007/s00394-022-02942-8) found no clear link with strokes either way." },
      { q: "Is every plant-based diet healthy?", a: "No. Studies of US health workers score plant foods as healthy, such as whole grains, vegetables and nuts, or less healthy, such as sweet drinks and refined grains. More of the healthy ones went with fewer deaths, and more of the others with more." },
      { q: "Do vegans live longer than vegetarians?", a: "Nobody knows yet. In the 2013 study of Adventists, vegans had 15% fewer deaths than non-vegetarians, but the range included no difference. A [2024 update](https://doi.org/10.1016/j.ajcnut.2024.07.028) did find fewer deaths in vegans than in non-vegetarians. Few people in these studies were vegan." },
    ],
    discuss: [
      "Adventists are often non-smokers and drink little. How does that make a study of them more useful, and how less?",
      "The German study compared vegetarians with other health-conscious people. Why does the comparison group matter so much?",
      "“Plant-based” can mean a score and not a diet without meat. How could that confuse a headline?",
      "How would you test whether the diet, and not the lifestyle, makes the difference?",
    ],
    sides: [
      { says: "Vegetarian or plant-based diets go with fewer deaths", papers: [
        { wid: "W2154622069", quote: "Vegetarian diets are associated with lower all-cause mortality and with some reductions in cause-specific mortality." },
        { wid: "W2964742986", quote: "Diets higher in plant foods and lower in animal foods were associated with a lower risk of cardiovascular morbidity and mortality in a general population." },
        { wid: "W2968478820", quote: "Improving plant-based diet quality over a 12-year period was associated with a lower risk of total and CVD mortality" },
        { wid: "W4402943431", quote: "Vegetarian, including vegan, dietary patterns were associated with reduced risk for CVD incidence [Relative Risk: 0.85 (0.79, 0.92)] and CVD mortality [Hazard Ratio: 0.92 (0.85, 0.99)] compared to non-vegetarian diets." }] },
      { says: "No clear difference in deaths", papers: [
        { wid: "W2149382422", quote: "Within the cohort, vegetarian compared with nonvegetarian diet had no effect on overall mortality" },
        { wid: "W4206571140", quote: "In this study of black Americans, we observed that, unlike in prior studies, greater adherence to a plant-based diet was not associated with CVD or all-cause mortality." },
        { wid: "W2256129474", quote: "but not of total cardiovascular and cerebrovascular diseases, all-cause mortality and mortality from cancer" }] },
    ],
    also: [
      { title: "Mortality in vegetarians and comparable nonvegetarians in the United Kingdom", year: 2016, url: "https://doi.org/10.3945/ajcn.115.119461", says: "60,310 people, 20,324 of them vegetarian. Deaths overall were similar in vegetarians and regular meat eaters." },
      { title: "Vegetarian diet and all-cause mortality: Evidence from a large population-based Australian cohort - the 45 and Up Study", year: 2017, url: "https://doi.org/10.1016/j.ypmed.2016.12.044", says: "243,096 people followed for about six years. It found no clear difference in deaths between vegetarians and others." },
      { title: "Cause-specific and all-cause mortalities in vegetarian compared with those in nonvegetarian participants from the Adventist Health Study-2 cohort", year: 2024, url: "https://doi.org/10.1016/j.ajcnut.2024.07.028", says: "A longer look at the Adventists. Vegetarians had 11% fewer deaths at age 65. At 85 there was no clear difference, and more older vegetarians died of stroke and dementia." },
      { title: "Risks of ischaemic heart disease and stroke in meat eaters, fish eaters, and vegetarians over 18 years of follow-up: results from the prospective EPIC-Oxford study", year: 2019, url: "https://doi.org/10.1136/bmj.l4897", says: "UK vegetarians had less heart disease than meat eaters, and 20% more strokes." },
      { title: "Vegetarian and vegan diets and the risk of cardiovascular disease, ischemic heart disease and stroke: a systematic review and meta-analysis of prospective cohort studies", year: 2023, url: "https://doi.org/10.1007/s00394-022-02942-8", says: "Vegetarians had 15% less heart and blood-vessel disease. The link with strokes was not clear." },
      { wid: "W7252272218", says: "A 2026 study of 203,275 US health workers: healthy plant-based diets went with less heart disease, whether or not they held a lot of ultra-processed food." },
      { title: "Vegetarian diet and likelihood of becoming centenarians in Chinese adults aged 80 y or older: a nested case-control study", year: 2026, url: "https://doi.org/10.1016/j.ajcnut.2025.101136", says: "Among 5,203 people over 80, vegetarians had 19% lower odds of reaching 100. The link was clear only in people who were underweight." },
    ],
    differ: [
      "Who vegetarians are compared with. The German study compared them with other health-conscious people and saw no difference between the two. Both groups had far fewer deaths than the general population, so lifestyle may explain much of it.",
      "Two different ideas. Some papers compare people who eat no meat with people who do. Others give everyone a score for how much plant food they eat, and many people with a high score still eat meat.",
      "Which plant foods. Scores that count sweet drinks and refined grains as plant foods can hide a benefit from the healthier ones.",
      "Who was studied. The result for Black Americans in Mississippi comes from 3,635 people and 597 deaths, far fewer than the other US studies. Its range would still allow a modest benefit or a modest harm.",
      "Age. In the newer Adventist results, the difference shrank with age and was no longer clear at 85.",
    ],
    unknown: [
      "Whether the diet is the cause. People were not told what to eat in any study quoted here, and vegetarians often smoke less and move more.",
      "How vegans fare over a lifetime. Few people in these studies were vegan.",
    ],
    records: ["QHE5HWRI", "QPAF44A2"],
  },
  {
    slug: "ultra-processed-food-depression", library: "ultra-processed-foods-health",
    question: "Does ultra-processed food cause depression?",
    answer: "Nobody has shown that it does. People who eat the most ultra-processed food have more depression later: about 32% more in a 2024 review of six studies. But low mood may also change what people eat, and other parts of life may affect both. A 2026 pilot trial with 20 patients points the same way but was too small.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W4283277309", value: "hazard ratio: 1.22, 95%CI 1.16 to 1.28", what: "Later depression in people who ate more of this food, in a 2022 review: 22% more. Only two studies that followed people stood behind it." },
      { wid: "W2935870862", value: "1.21 (95% confidence interval = 1.15-1.27)", what: "New depressive symptoms in French adults for each extra 10% of this food in the diet: 21% more." },
      { wid: "W4361297402", value: "odds ratio 1.31; 95% CI 1.04-1.64", what: "Repeated depressive symptoms in the fifth of British civil servants who ate the most of it: 31% higher odds." },
      { wid: "W4384303375", value: "1.22 (1.13-1.31), 1.13 (1.05-1.22), and 1.26 (1.17-1.36)", what: "New depression diagnoses in a UK study of 183,474 people, for those who ate the most. The three figures measure the food by servings, by energy and by weight." },
    ],
    asked: [
      { q: "Can depression make people eat more ultra-processed food?", a: "It may. A 2026 study of 6,639 Australian pupils found links in both directions at first. After it allowed for sleep and screen time, only one stayed: more of this food went with more symptoms later. Adults may differ." },
      { q: "Has a trial tested it?", a: "A small one. In a [2026 pilot trial](https://doi.org/10.1001/jamapsychiatry.2026.2320), 20 adults with depression ate as usual for four weeks and cut down on ultra-processed food for another four. Their depression scores were lower while they cut down. They knew which diet they were on, and the trial was built to test whether the plan was practical." },
      { q: "Should I change my diet to treat depression?", a: "The papers here cannot answer that. Almost all of them observe people and do not treat anyone. If you have symptoms of depression, talk to a doctor or another health professional." },
    ],
    discuss: [
      "People who feel low may cook less. How could a study tell that apart from food affecting mood?",
      "Only 2 of the 17 studies in the 2022 review followed people over time. Why does that matter?",
      "In the pilot trial, people knew which diet they were on. How could that change what they report?",
      "Is it the processing, or the sugar, salt and fat in the food? How would you design a study to find out?",
    ],
    sides: [
      { says: "More ultra-processed food goes with more depression", papers: [
        { wid: "W4283277309", quote: "greater ultra-processed food intake was associated with increased risk of subsequent depression (hazard ratio: 1.22, 95%CI 1.16 to 1.28)" },
        { wid: "W2935870862", quote: "Overall, UPF consumption was positively associated with the risk of incident depressive symptoms" },
        { wid: "W4361297402", quote: "high intakes of ultra-processed foods were associated with increased odds of recurrent depressive symptoms" },
        { wid: "W4384303375", quote: "Our findings revealed that UPF consumption is associated with depression or anxiety." },
        { wid: "W4368362908", quote: "Higher ultra-processed food intake at baseline was associated with subsequent elevated psychological distress as an indicator of depression at follow-up." },
        { wid: "W7252671545", quote: "Higher prior and cumulative UPF consumption were associated with increased risk of depressive and anxiety symptoms across adolescence" }] },
      { says: "A link is not proof of a cause", papers: [
        { wid: "W7252560017", quote: "do not establish that processing itself or individual ingredients cause depression" },
        { wid: "W4377030171", quote: "The present study precludes any causal conclusions." }] },
    ],
    also: [
      { title: "Reducing Ultraprocessed Foods From the Diets of Patients With Depression", year: 2026, url: "https://doi.org/10.1001/jamapsychiatry.2026.2320", says: "A pilot trial with 20 adults with depression. Scores were lower in the four weeks with less ultra-processed food. It was small, and nobody was blind to the diet." },
      { title: "The association of ultra-processed food consumption with adult mental health disorders: a systematic review and dose-response meta-analysis of 260,385 participants", year: 2023, url: "https://doi.org/10.1080/1028415X.2022.2110188", says: "A review that found 11% more depression for each extra 10% of daily energy from ultra-processed food." },
      { wid: "W4386887189", says: "More than 31,000 US nurses, followed for years. Those who ate the most had 34% more depression later, or 49% more when it was defined strictly." },
      { wid: "W4392600894", says: "A 2024 review of reviews graded the evidence for depression “highly suggestive”, its second-highest class, and the quality of that evidence as low." },
      { wid: "W4317508547", says: "Among 596 young Italian adults, those who ate the most had higher odds of depressive symptoms, even after the quality of the rest of the diet was taken into account. It asked them once." },
      { wid: "W4311728822", says: "A survey of 94,767 Brazilian pupils linked more kinds of ultra-processed food in a day with more frequent symptoms of poor mental health. It asked them once." },
      { title: "Adherence to the ultra-processed dietary pattern and risk of depressive outcomes: Findings from the NutriNet Brasil cohort study and an updated systematic review and meta-analysis", year: 2024, url: "https://doi.org/10.1016/j.clnu.2024.03.028", says: "Six studies that followed people. Those who ate the most had 32% more depression later." },
    ],
    differ: [
      "Asked once or followed. Many studies ask about food and mood at the same time, so they cannot show which came first. The French, British and Australian studies followed people for years, which is stronger and still not proof.",
      "What counts as depression. Some studies use a questionnaire about symptoms, some use a doctor’s diagnosis, and the Australian study of adults used a score for distress.",
      "How the food is measured. Counting servings, energy or weight gives different figures for the same people.",
      "What else differs. People who eat a lot of this food may also sleep less, smoke more, earn less or eat worse overall. Studies allow for these in different ways, and some of the effect may remain.",
      "Overlap. The 2022 review’s figure rests on a French and a Spanish study, and the French one is also quoted here. The 2024 review of reviews gives the same figure, so these are not separate findings.",
    ],
    unknown: [
      "Whether cutting down treats or prevents depression. The pilot trial points that way and cannot settle it.",
      "Which part would matter. A 2026 review says that the processing itself has not been shown to be the cause, and neither have single ingredients.",
    ],
    records: ["QQGDAXEN", "QXBAQDHO"],
  },
  {
    slug: "social-media-teen-sleep", library: "social-media-teen-mental-health",
    question: "Does social media affect teenagers’ sleep?",
    answer: "Teenagers who say they use social media a lot, above all at night, tend to report worse sleep. Studies that track phones are mixed: one of 85 teenagers found no link with time spent, and one of 155 found worse sleep after social media right before bed. Most studies only ask once, so cannot show which comes first.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2415849311", value: "467 Scottish adolescents", what: "In a 2016 survey. Use at night went with poorer sleep, even after anxiety, depression and self-esteem were taken into account." },
      { wid: "W7124160785", value: "Eighty-five adolescents", what: "In a 2026 study that measured sleep and social media use for 14 days and did not rely on memory. It found no link." },
      { wid: "W4409097211", value: "(N = 4810", what: "Swedish pupils asked three times in a year. More screen time of any kind went with worse sleep within three months." },
      { wid: "W4416591153", value: "insomnia by 14.5%", what: "Fewer symptoms after a week off social media, in US adults aged 18 to 24. They chose to take the week off, and nobody was compared with them." },
    ],
    asked: [
      { q: "Is it social media, or any screen before bed?", a: "It is hard to tell them apart. A [2024 study](https://doi.org/10.1001/jamapediatrics.2024.2914) filmed 79 young people in the evening. Screens in the two hours before bed had no link with most measures of sleep that night, though people fell asleep later. Screens used once in bed went with less sleep, above all gaming." },
      { q: "Would a break from social media help?", a: "Perhaps for a while. In a [2026 pilot trial](https://doi.org/10.1111/camh.70118) with 82 UK teenagers, a 21-day break from smartphones and social media went with tentative gains in sleep. They were gone two months later." },
      { q: "How much sleep is lost?", a: "Perhaps not much. A [2020 study](https://doi.org/10.7717/peerj.8427) of UK teenagers found about 9 minutes less sleep on weekdays for each extra hour of screen time a day, and 1 minute less when screens were used in the 30 minutes before bed." },
    ],
    discuss: [
      "Why might a teenager’s memory of their phone use differ from what the phone recorded?",
      "Someone who can’t sleep may reach for a phone. How could a study tell which came first?",
      "In the week-long break, people chose to take part. How could that change the result?",
      "Is “time on social media” the right thing to measure? What would you measure instead?",
    ],
    sides: [
      { says: "More social media goes with worse sleep", papers: [
        { wid: "W2415849311", quote: "Nighttime-specific social media use predicted poorer sleep quality after controlling for anxiety, depression and self-esteem." },
        { wid: "W3137336828", quote: "poor sleep quality had a statically significant relationship with social media use (P-Value = 0.02)" },
        { wid: "W2908500884", quote: "Greater social media use related to online harassment, poor sleep, low self-esteem and poor body image; in turn these related to higher depressive symptom scores." },
        { wid: "W7128617290", quote: "Problematic mobile phone use and social media use were prospectively associated with higher depressive, somatic, attention/deficit, oppositional defiant, and conduct problems scores; suicidal behaviors; sleep disturbance; and substance initiation." }] },
      { says: "Time on social media does not predict sleep", papers: [
        { wid: "W7124160785", quote: "SMU duration neither moderated nor directly predicted psychopathology or sleep." },
        { wid: "W4293506698", quote: "Only frequency of posting on Facebook, but not general usage, was associated with poorer sleep quality." }] },
    ],
    also: [
      { title: "Social media use and adolescent sleep patterns: cross-sectional findings from the UK millennium cohort study", year: 2019, url: "https://doi.org/10.1136/bmjopen-2019-031161", says: "11,872 UK teenagers. Very heavy users had about twice the odds of falling asleep late on school days, compared with average users." },
      { title: "Screen Use at Bedtime and Sleep Duration and Quality Among Youths", year: 2024, url: "https://doi.org/10.1001/jamapediatrics.2024.2914", says: "Cameras and wrist sensors on 79 young people in New Zealand. Screens before bed had no link with most measures of that night’s sleep. Screens in bed went with shorter sleep." },
      { title: "Teenage sleep and technology engagement across the week", year: 2020, url: "https://doi.org/10.7717/peerj.8427", says: "Found links between screens and sleep that it calls very small." },
      { title: "Interplay between social media use, sleep quality, and mental health in youth: A systematic review", year: 2021, url: "https://doi.org/10.1016/j.smrv.2020.101414", says: "In five studies that followed young people over time, frequent social media use went with worse sleep later." },
      { title: "Innovations in Practice: A pilot randomised trial on smartphone and social media abstinence – effects on sleep quality and psychological wellbeing in adolescents", year: 2026, url: "https://doi.org/10.1111/camh.70118", says: "82 UK teenagers. Sleep seemed to improve after 21 days without, and the gain did not last." },
      { wid: "W4391647435", says: "A 2024 overview says studies link social media with worse sleep, but too few are long enough to say which way the effect runs." },
      { title: "Adolescents’ Digital Nightlife: The Comparative Effects of Day- and Nighttime Smartphone Use on Sleep Quality", year: 2024, url: "https://doi.org/10.1177/00936502241276793", says: "155 teenagers, phones tracked for 21 days. Daytime use had no clear link with sleep quality. Social media right before bed, and phone use after bedtime, went with worse sleep." },
      { title: "Longitudinal Between- and Within-Person Associations Among Screen Time, Bedtime, and Daytime Sleepiness Among Adolescents: Three-Wave Prospective Panel Study", year: 2026, url: "https://doi.org/10.2196/78972", says: "Czech teenagers asked three times. More screen time was followed by later bedtimes, and later bedtimes by more screen time." },
      { title: "The impact of screen use on sleep health across the lifespan: A National Sleep Foundation consensus statement", year: 2024, url: "https://doi.org/10.1016/j.sleh.2024.05.001", says: "A panel of experts reviewed the research and agreed that screen use impairs sleep in children and teenagers." },
    ],
    differ: [
      "Asked or measured. The Scottish study asked teenagers about their use and their sleep. The 2026 study used records from the phone and a sensor on the wrist. People often misjudge both.",
      "Size. The measured study had 85 people. It could miss a small link that a survey of thousands would see. The study that found a link only with posting on Facebook had 41 girls, and those with problem use slept less.",
      "Time or trouble. The 2026 US study that found worse sleep a year later asked about problem use, such as feeling unable to stop, and not about hours.",
      "When. Use at night went with worse sleep in the Scottish study, over and above low mood. Hours over the whole day may matter less.",
      "Social media or screens. The Swedish study measured all screen time, so its result may not be about social media.",
      "Overlap. Three of the UK papers (2018, 2019 and 2020) use the same group of about 11,000 teenagers.",
    ],
    unknown: [
      "Which way it runs. Poor sleep may lead to more time on the phone. Few studies followed the same teenagers, and fewer changed what they did.",
      "Whether a lasting change helps. The one trial with teenagers listed here was a small pilot, and its gains faded.",
    ],
    records: ["QFEPHRIK", "QR5FHAQY"],
  },
  {
    slug: "crime-prediction-algorithm-bias", library: "ml-fairness",
    question: "Are crime-prediction algorithms racially biased?",
    answer: "It depends on what you mean by fair. Tools that score a person’s risk can predict re-arrest about equally well for Black and White people. Yet one of them wrongly marked Black people as high risk about twice as often. When re-arrest rates differ between groups, an imperfect tool cannot be fair in every sense at once.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W2546836975", value: "34,794 federal offenders", what: "People in a US study of one risk tool. A given score meant the same chance of re-arrest for Black and White people." },
      { wid: "W2546836975", value: "66 percent", what: "Share of the gap in average scores between Black and White people that came from criminal history, in the same study." },
      { wid: "W2599025709", value: "six kinds of fairness", what: "At least that many are found in a 2018 review. Some cannot be had together." },
      { wid: "W2785011159", value: "137 features", what: "Used by COMPAS, a tool sold to US courts, according to this study. A simple formula with two did about as well." },
    ],
    asked: [
      { q: "What is COMPAS?", a: "A commercial tool that scores how likely a defendant is to commit another crime. In 2016 the news site ProPublica reported that it was biased against Black defendants. A [2017 paper](W2543774860) using the same kind of data found that 45% of Black defendants who did not reoffend were wrongly marked high risk, against 23% of White ones. Three researchers replied that the analysis was faulty. Much of the argument is about which measure of fairness to use." },
      { q: "Why can’t a tool simply be fair to everyone?", a: "Because fairness has several meanings. One is that a score means the same chance of re-arrest in every group. Another is that mistakes are equally common in every group. A 2017 paper shows that no imperfect tool can do both when re-arrest rates differ between groups." },
      { q: "Would people decide more fairly?", a: "The evidence is mixed. In one 2018 study, people without training predicted about as well as COMPAS, with similar fairness. A [2020 study](https://doi.org/10.1126/sciadv.aaz0652) repeated that result, but algorithms did better in three other sets of data. In a [2018 simulation](https://doi.org/10.1093/qje/qjx032), using predictions for bail could cut both jailing and racial gaps." },
    ],
    discuss: [
      "Two meanings of fairness can’t both be met. Who should choose between them: the company, the court or the law?",
      "These tools predict arrests, not crimes. Why does that difference matter?",
      "Criminal history explains much of the gap in scores. Does that make the gap fair?",
      "If a tool and a judge make the same number of mistakes, which would you want, and why?",
    ],
    sides: [
      { says: "The tools can treat groups unequally", papers: [
        { wid: "W2543774860", quote: "We then show how disparate impact can arise when an RPI fails to satisfy the criterion of error rate balance." },
        { wid: "W2785011159", quote: "the widely used commercial risk assessment software COMPAS is no more accurate or fair than predictions made by people with little or no criminal justice expertise" }] },
      { says: "The tools are not biased in themselves", papers: [
        { wid: "W2546836975", quote: "the instrument strongly predicts arrest for both Black and White offenders, and a given score has essentially the same meaning—that is, the same probability of recidivism—across groups" },
        { wid: "W2778670458", quote: "We think ProPublica's report was based on faulty statistics and data analysis, and that the report failed to show that the COMPAS itself is racially biased, let alone that other risk instruments are biased." }] },
      { says: "No tool can be fair in every sense", papers: [
        { wid: "W2599025709", quote: "Except in trivial cases, it is impossible to maximize accuracy and fairness at the same time and impossible simultaneously to satisfy all kinds of fairness." },
        { wid: "W2900885930", quote: "we explicate the various choices and assumptions made---often implicitly---to justify the use of prediction-based decisions" }] },
    ],
    also: [
      { title: "Measuring Racial Discrimination in Algorithms", year: 2021, url: "https://doi.org/10.1257/pandp.20211080", says: "In New York City bail data, a complex algorithm and a simple one both discriminated against Black defendants, although neither was given their race." },
      { title: "Human Decisions and Machine Predictions", year: 2018, url: "https://doi.org/10.1093/qje/qjx032", says: "A simulation of bail decisions. Predictions could cut crime or jailing, and racial gaps with them." },
      { title: "The limits of human predictions of recidivism", year: 2020, url: "https://doi.org/10.1126/sciadv.aaz0652", says: "Repeated the 2018 comparison of people with COMPAS and agreed with it. In three other sets of data, algorithms beat people." },
      { title: "Algorithmic Risk Assessment in the Hands of Humans", year: 2024, url: "https://doi.org/10.1257/pol.20220620", says: "What happened when judges got risk scores for sentencing. Judges changed some sentences but often departed from the advice. There was no detectable gain in public safety and no fall in prison sentences." },
      { title: "Too risky to use, or too risky not to? Lessons learned from over 30 years of research on forensic risk assessment with Indigenous persons.", year: 2024, url: "https://doi.org/10.1037/bul0000414", says: "A review of 91 studies. Most risk tools predicted moderately well, but often differed between Indigenous and White people." },
    ],
    differ: [
      "Different meanings of fair. Papers that call a tool unbiased mostly check whether a score means the same in each group. Papers that see a problem look at who is wrongly labelled high risk. Both can be right about the same tool.",
      "Different tools. The study of 34,794 people tested the PCRA, used for people under federal supervision. The ProPublica argument is about COMPAS. A result for one does not carry over to the other.",
      "Arrest is not crime. The tools learn from arrests and are judged by them. If police arrest one group more for the same behaviour, a tool can look accurate and still pass that on.",
      "A tool or its use. Equal scores can still lead to unequal results, depending on what a court does with them.",
      "Who did the work. The two papers that defend the tools share an author, who helped to build the PCRA.",
      "People, not places. This page is about tools that score a person. Tools that tell police where to patrol are a separate question.",
    ],
    unknown: [
      "How much bias there is in the arrest data. None of the quoted papers could measure crime that was never recorded.",
      "Whether the tools make real decisions fairer. Most of the papers study predictions, and few study what judges then do.",
    ],
    records: ["QHRLEQU6"],
  },
  {
    slug: "working-from-home-happiness", library: "remote-work-productivity",
    question: "Does working from home make people happier at work?",
    answer: "Usually a little, when people choose it or do it for part of the week. Two trials at one Chinese company found higher job satisfaction and about a third to a half fewer people quitting. But when the pandemic forced people home, several surveys found lower satisfaction, more stress or no clear change.",
    published: "2027-01-02", updated: "2027-01-02",
    numbers: [
      { wid: "W4399567465", value: "1,612 employees", what: "In a six-month trial at a Chinese technology company. Two days a week at home raised job satisfaction and cut quitting by a third." },
      { wid: "W4392363815", value: "108 studies (k = 110, N = 45,288)", what: "Pooled in a 2024 review. More remote work went with small gains in job satisfaction." },
      { wid: "W3176976445", value: "work satisfaction (β = -0.190; p < 0.01)", what: "Lower satisfaction with more remote work, in 1,285 answers from Latin America in April and May 2020." },
      { wid: "W2119510391", value: "46 studies in natural settings involving 12,883 employees", what: "A 2007 review that found small gains, long before the pandemic." },
    ],
    asked: [
      { q: "How many days at home is best?", a: "Two or three may suit many people. In a nine-week experiment at one organisation in Bangladesh, those who spent around two days a week in the office reported more satisfaction and better balance than those who came in more or less often. A 2007 review found that more than two and a half days at home a week harmed relations with colleagues." },
      { q: "Does it improve work-life balance?", a: "It depends on the setting. A [trial at an Italian company](https://doi.org/10.1287/mnsc.2023.4767) found better balance with one flexible day a week. Pandemic surveys found worse balance in Latin America and the Philippines, and no effect in Dubai." },
      { q: "Is happiness the same as productivity?", a: "No. In one Chinese trial people were happier and did 13% more work. In another they were happier and their performance did not change. In some surveys people felt more productive and less satisfied." },
    ],
    discuss: [
      "In one trial, only people who volunteered could work from home. What does that mean for everybody else?",
      "Many surveys were made in spring 2020. What else was going on that could affect how people felt?",
      "A survey finds that satisfied people work from home more. Which could be the cause?",
      "Would you give up part of your pay to work from home? What would you want to know first?",
    ],
    sides: [
      { says: "People are more satisfied", papers: [
        { wid: "W4399567465", quote: "We found that hybrid working improved job satisfaction and reduced quit rates by one-third." },
        { wid: "W2161708711", quote: "Home workers also reported improved work satisfaction, and their attrition rate halved, but their promotion rate conditional on performance fell." },
        { wid: "W2119510391", quote: "Telecommuting also had beneficial effects on more distal outcomes, such as job satisfaction, performance, turnover intent, and role stress." },
        { wid: "W4226061106", quote: "work from home has a positive and significant effect on work-life balance, job satisfaction and employee performance" },
        { wid: "W4391855417", quote: "Workers who spent around two days in the office each week on average self-reported greater work-life balance, more job satisfaction, and lower isolation from colleagues compared to workers who spent more or fewer days in the office." }] },
      { says: "No change, or less satisfied", papers: [
        { wid: "W3176976445", quote: "remote work in pandemic times increased perceived stress (β = 0.269; p < 0.01), reduced work-life balance (β = -0.225; p < 0.01) and work satisfaction (β = -0.190; p < 0.01)" },
        { wid: "W4309609053", quote: "time spent teleworking have no significant effect on job satisfaction" },
        { wid: "W4225997567", quote: "The work location has not been found to affect job satisfaction significantly." }] },
    ],
    also: [
      { title: "Smart Working: Work Flexibility Without Constraints", year: 2024, url: "https://doi.org/10.1287/mnsc.2023.4767", says: "A trial at a large Italian company. One day a week with a free choice of place and hours improved well-being and work-life balance, and raised productivity." },
      { wid: "W4390726154", says: "University teachers in Poland who were sent home in the pandemic were less satisfied, although they felt more productive." },
      { wid: "W3164473414", says: "Among 396 call centre and office staff in the Philippines, more time at home went with worse work-life balance." },
      { wid: "W4285406601", says: "Among 96 office staff in Dubai, remote work had no clear effect on work-life balance." },
      { wid: "W4409274042", says: "Among 241 remote workers in four South American countries, good conditions for home working went with more satisfaction, partly through better balance and less stress." },
      { title: "How Do Different Remote Work Arrangements Impact Employee Job Satisfaction and Retention?", year: 2026, url: "https://doi.org/10.1287/mnsc.2024.07017", says: "Nearly 165,000 employees. The link between remote work and satisfaction shrank a lot once pay, job and workplace were taken into account, and remote workers were more likely to plan to leave." },
    ],
    differ: [
      "Chosen or forced. In the Chinese call centre trial only people who wanted to work from home took part. In spring 2020 people were sent home, often with children there and no desk.",
      "Some days or every day. The trial at the technology company kept three office days. Full-time home working can bring loneliness, and the 2024 review found that remote work raises both freedom and isolation, which pull in opposite directions.",
      "A trial or a survey. Four of the studies are experiments. Most of the rest are surveys at one point in time, which cannot show what caused what.",
      "Who answered. Several surveys come from one company or one trade, with between 96 and 421 people.",
      "One company. Both Chinese trials were at the travel firm Ctrip, now called Trip.com. James Liang, its co-founder and chairman, co-wrote both papers. The authors of the hybrid trial say the company gave no funding.",
    ],
    unknown: [
      "Whether the gains last. The trials ran for nine weeks to nine months, and people may get used to working at home.",
      "How it works in jobs with low pay or poor housing. The trials covered office and call centre staff.",
    ],
    records: ["QKPK6XV2", "QWV5SAOT"],
  },
];

export const topicsOfRecord = (qid: string): Topic[] => TOPICS.filter((t) => t.records.includes(qid));
