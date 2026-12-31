// Topic pages (/topics/<slug>/): one question people search for, and what the papers in the library found on it. The words
// under "Our summary" are ours, written with AI from the papers named here (their abstracts, and the full text where we hold
// it). Quotes are the papers' own words, exactly as in the stored abstracts (backend/tests/api/test_topics.py checks every
// one). Titles, years, links and each record's status are read from the data when the site is built, never typed here.
export interface TopicPaper { wid: string; quote: string }
export interface TopicSide { says: string; papers: TopicPaper[] }
export interface Topic {
  slug: string; library: string; question: string;
  /** the short answer, also the page's search snippet */
  answer: string;
  /** at least two groups of papers; the quoted papers may come from anywhere in the page's library */
  sides: TopicSide[];
  differ: string[]; unknown: string[];
  /** the question records behind the page */
  records: string[];
}

export const TOPICS: Topic[] = [
  {
    slug: "ultra-processed-food-heart-disease", library: "ultra-processed-foods-health",
    question: "Is ultra-processed food linked to heart disease deaths?",
    answer: "Reviews that pool several studies say yes, but they rate the quality of that evidence differently. A 2021 review and a 2024 one put cardiovascular deaths about 50% higher in people who eat the most. A study of 114,064 US health workers found no link with these deaths. All of these studies only observed people, so none shows that the food is the cause.",
    sides: [
      { says: "High intake goes with more cardiovascular deaths or disease", papers: [
        { wid: "W4392600894", quote: "convincing evidence (class I) supported direct associations between greater ultra-processed food exposure and higher risks of incident cardiovascular disease related mortality (risk ratio 1.50, 95% confidence interval 1.37 to 1.63; GRADE=very low)" },
        { wid: "W4391883887", quote: "Moderate certainty of evidence was found for all-cause mortality (Summary Risk Ratio per 50 g: 1.02; 95% confidence Interval (CI): 1.01, 1.03), cardiovascular disease incidence and mortality (per 50 g/d: 1.04; 95% CI: 1.02, 1.06, and 1.05; 95% CI: 1.01, 1.08)" },
        { wid: "W4206793787", quote: "Our results showed that UPF consumption was related to an enhanced risk of all-cause mortality (HR = 1.21; 95% CI: 1.13, 1.30; I2 = 21.9%; p < 0.001), cardiovascular diseases (CVDs)-cause mortality (HR = 1.50; 95% CI: 1.37, 1.63; I2 = 0.0%; p < 0.001)" },
        { wid: "W4402126601", quote: "Meta-analysing 22 prospective studies showed that total UPF intake at the highest category (vs. lowest) was associated with 17% (11%-24%), 23% (12%-34%), and 9% (3%-15%) higher CVD, CHD, and stroke risk." },
        { wid: "W3124608917", quote: "High consumption of ultra-processed foods is associated with increased risks of overall cardiovascular and heart disease mortality." }] },
      { says: "No link with cardiovascular deaths", papers: [
        { wid: "W4396779463", quote: "No associations were found for cancer or cardiovascular mortality." },
        { wid: "W2917808568", quote: "No association with CVD mortality was observed (P-trend=0·86)." }] },
    ],
    differ: [
      "These are not all separate findings. The study of 91,891 US adults (2021) is one of the four studies behind the 2021 review’s figure for cardiovascular deaths. So is the 2019 US study, which found no link. The 2024 umbrella review in the BMJ takes its figure for heart disease deaths from that same 2021 review. Its 50% figure for cardiovascular deaths comes from another review, and we could not check which studies are in that one.",
      "The quality ratings differ. One 2024 umbrella review rates the evidence on cardiovascular deaths as very low quality. The other finds moderate certainty for a different measure: about 5% more risk for each 50 g eaten a day.",
      "Dying of a disease is not the same as getting it. In the health workers, high intake did not go with more cardiovascular deaths. A study of overlapping groups of US health workers did find 11% more cardiovascular disease in those who ate the most.",
      "Diet as a whole. Among health workers with similar diet quality, ultra-processed food showed no consistent link with deaths.",
    ],
    unknown: [
      "Whether the processing itself matters, or whether eating a lot of this food is mainly a sign of a poor diet. One of the umbrella reviews says this is unclear.",
      "Which foods matter most. In the health workers, ready-to-eat meat, poultry and seafood products showed the strongest links with deaths.",
      "What a trial that changed people’s diets for years would show. None of the papers quoted here is one.",
    ],
    records: ["Q7LJ63UJ", "QX65IGGZ", "QHHTH2IP", "QOKO6WAG"],
  },
  {
    slug: "moderate-drinking-live-longer", library: "moderate-drinking-health",
    question: "Do moderate drinkers live longer?",
    answer: "Heavier drinking is linked to a higher risk of death. For light and moderate drinking, studies disagree. Many large ones, including one of 918,529 US adults, saw lower death rates than in people who never drank. A large review that corrected for unfair comparisons found no significant benefit, and genetic evidence from men in China found no protection.",
    sides: [
      { says: "Lower death rates in light or moderate drinkers", papers: [
        { wid: "W4379742257", quote: "Compared with lifetime abstainers, current infrequent, light, or moderate drinkers were at a lower risk of mortality from all causes" },
        { wid: "W7241582280", quote: "Compared with low alcohol consumption, moderate alcohol consumption was associated with lower all-cause and cardiovascular mortality, whereas never drinking was associated with lower all-cause, cardiovascular, and cancer mortality." },
        { wid: "W2109129984", quote: "Secondary analysis of mortality from all causes showed lower risk for drinkers compared with non-drinkers (relative risk 0.87 (0.83 to 0.92))." },
        { wid: "W2004808523", quote: "Persons with stable patterns of light and moderate alcohol intake had the lowest all-cause mortality." }] },
      { says: "No clear benefit, or a risk that starts low", papers: [
        { wid: "W4362475462", quote: "daily low or moderate alcohol intake was not significantly associated with all-cause mortality risk, while increased risk was evident at higher consumption levels, starting at lower levels for women than men" },
        { wid: "W2311763102", quote: "low-volume alcohol consumption has no net mortality benefit compared with lifetime abstention or occasional drinking" },
        { wid: "W4388871514", quote: "There was no genetic evidence of protection from moderate drinking for all-cause and cause-specific mortality, including CVD." },
        { wid: "W7125738478", quote: "These findings do not support a protective interpretation of low-level alcohol consumption" }] },
      { says: "Heavier drinking: more deaths", papers: [
        { wid: "W2171583333", quote: "HRs comparing extreme drinkers (≥30 g/day in women and ≥60 g/day in men) to moderate drinkers (0.1-4.9 g/day) were 1.27 (95% CI 1.13 to 1.43) in women and 1.53 (1.39 to 1.68) in men." },
        { wid: "W4379742257", quote: "heavy drinkers had a significantly higher risk of mortality from all causes, cancer, and accidents (unintentional injuries)" }] },
    ],
    differ: [
      "Who the non-drinkers are. Some people stop drinking because they are ill. If they are counted as non-drinkers, drinkers look healthier than they are. In the 2016 review, low-volume drinkers had a relative risk of 0.86 before correcting for this and for study quality, and 0.97, no longer significant, after it. The 2023 review is an update of that one, so the two are not separate evidence.",
      "That does not explain everything. The US study compared drinkers with people who had never drunk, and light and moderate drinkers still had lower death rates.",
      "Which drinkers are compared. In the Swedish study of 81,598 people, both moderate drinkers and people who never drank had lower death rates than very light drinkers. In the Korean study of 1.1 million, light drinkers had higher death rates than occasional drinkers. The 2011 review’s figure of 0.87 is for all drinkers together, not moderate ones.",
      "Other differences between people. The Chinese study looked at the same question in two ways. When it compared what people said they drank, moderate drinkers did best. When it used genes that affect how much men drink, the risk rose steadily with more alcohol.",
    ],
    unknown: [
      "Whether light drinking has any benefit of its own. None of the papers quoted here is a trial that assigned people to drink or not.",
      "Whether the genetic result holds outside China and in women, few of whom drank in that study.",
      "Where the risk starts to rise. The 2023 review found that it does so at lower amounts for women than for men.",
    ],
    records: ["QKTPWYOQ", "QUU5YDZB"],
  },
  {
    slug: "moderate-drinking-colorectal-cancer", library: "moderate-drinking-health",
    question: "Does moderate drinking raise the risk of colorectal cancer?",
    answer: "Heavy drinking is linked to more colorectal cancer. For light and moderate drinking, large studies disagree. A study of 23 million Koreans and a review of 139 studies link even light drinking to a higher risk. An analysis pooling 16 studies found slightly lower odds at up to two drinks a day. These studies observed people, so they cannot prove cause.",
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
    differ: [
      "What drinkers were compared with. The 23-million study used non-drinkers. The analysis of 16 studies used people who drank nothing or very little (up to 1 g a day). The Greek study used people who drank less than 12 g a day, and the study of Koreans under 50 used light drinkers. Non-drinkers can include people who gave up because of illness, which can make light drinking look safer than it is.",
      "How the studies were done. The 23-million study recorded what people drank and then followed them. The Greek study asked 250 people who already had cancer, and 250 who did not, about the past year, and its authors warn that memory may have affected the answers. Its patients were also older: 63 on average, against 55.",
      "Size. The Greek study is small and its ranges are wide, so it counts for much less here than the analysis of 16 studies, which covers 14,276 people with the cancer.",
      "The two Korean studies both use the country’s national health insurance data, so they are not fully separate evidence.",
    ],
    unknown: [
      "Whether light drinking is safer, harmful or neutral for this cancer. The difference found in the analysis of 16 studies was small, about 8%.",
      "Whether the type of drink matters. In the Greek study, red wine went with lower odds, clearly in men but not in women.",
      "What happens over a longer time. The 23-million study followed people for a median of 5.4 years, and cancers can take longer to appear.",
    ],
    records: ["QGJA62OO", "QZQNIE27"],
  },
  {
    slug: "saturated-fat-heart-disease", library: "diet-and-mortality",
    question: "Does saturated fat cause heart disease?",
    answer: "Cutting it seems to lower the combined risk of heart and blood-vessel events, but the effect on heart disease alone is less clear. A Cochrane review of 15 trials (56,675 people) found 17% fewer cardiovascular events with less saturated fat, and little or no effect on deaths. Other reviews of trials disagree, and what people eat instead may matter.",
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
    differ: [
      "What was counted. The Cochrane review’s 17% is for all cardiovascular events together. For deaths from heart disease and for non-fatal heart attacks it found little or no effect, and for heart disease events overall it called the evidence unclear. The 2016 re-analysis looked at deaths.",
      "Which trials count. The 2016 re-analysis pooled five trials with 10,808 people, including one in Minnesota whose full data were recovered decades later. The American Heart Association left Minnesota out of the four trials behind its 30%. Some trials appear in more than one of these reviews, so they are not separate evidence.",
      "What people eat instead. The American Heart Association paper says that swapping saturated fat for refined carbohydrates and sugars did not lower cardiovascular disease, while swapping it for polyunsaturated oil did. The Cochrane review found no significant difference between swapping it for polyunsaturated fat and swapping it for carbohydrate.",
      "How much the diet changed. In the 2006 trial of 48,835 women, saturated fat fell by only 2.9% of energy. The Cochrane review found that bigger cuts went with bigger benefits.",
      "Studies that only watch what people eat are weaker evidence than trials, and they disagree less than it seems. One review’s estimate for heart disease (1.06, range 0.95 to 1.17) overlaps with the estimate from two US groups (1.18, range 1.09 to 1.28).",
    ],
    unknown: [
      "Whether eating less saturated fat helps people live longer. The Cochrane review, whose abstract describes searches up to October 2019, found little or no effect on deaths.",
      "Which older trials should count. The authors of the 2016 re-analysis say unpublished results have made the benefit look larger than it is.",
      "Whether the food matters more than the fat. The 2020 review argues that whole-fat dairy, unprocessed meat and dark chocolate are not linked to more cardiovascular disease.",
    ],
    records: ["QB7MKWLZ", "Q72467Z3"],
  },
  {
    slug: "is-ego-depletion-real", library: "ego-depletion",
    question: "Is ego depletion real?",
    answer: "With the short tasks most studies use, the effect is tiny or absent. Three projects run in many labs, with 2,141, 1,775 and 3,531 people, found effects of 0.04 to 0.10, where 0.2 is usually called small. A 2025 project used a tiring task of 30 to 40 minutes with 2,078 people and found a larger effect, 0.31 to 0.35. We found no separate repeat of that in our library.",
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
        { wid: "W2060763381", quote: "Results revealed a significant effect of ego depletion on self-control task performance." }] },
      { says: "A longer task, with mixed results", papers: [
        { wid: "W2921388073", quote: "A significant ego-depletion effect was found in Study 1 (greater interference effect and accuracy decline in high inhibition demands than in control condition) but not in Study 2." }] },
    ],
    differ: [
      "How long the tiring task lasts. In the 23-lab project of 2016 it took seven and a half minutes. In the 2025 project it took 30 to 40 minutes, and its authors argue that this is why they found more.",
      "Unpublished results. Studies that find nothing are published less often. The 2014 paper re-analysed the data of the 2010 review, which had an average effect of 0.62. After correcting for this, it could not tell the effect from zero. That is why the 2010 review counts for less here.",
      "Plans fixed in advance. The projects of 2016, 2020 and 2021 set out their methods before collecting data, which leaves less room for chance findings. The abstract of the 2025 project does not say whether it did.",
      "Different tasks. The projects used different ways of tiring people’s self-control and of measuring it afterwards.",
    ],
    unknown: [
      "Whether the larger effect of long tasks holds up. The 2025 result points that way, but an earlier paper that used one hour of tiring work found an effect in one experiment (82 people) and not in the other (52 people).",
      "Whether it depends on how tired people feel. The 36-lab project saw a larger effect in people who reported more fatigue, but that was an exploratory result.",
    ],
    records: ["QZ6XTO7L", "QGESHM3J"],
  },
  {
    slug: "is-willpower-a-limited-resource", library: "ego-depletion",
    question: "Is willpower a limited resource?",
    answer: "The evidence for a supply that runs out is weak. Early papers proposed one, perhaps blood glucose. A 2015 set of meta-analyses strongly challenged the idea, and two large projects run in many labs found little or no drop in self-control after a short tiring task. A 2025 project found a drop after a long one, but tiring is not proof that a supply ran out.",
    sides: [
      { says: "Self-control uses up a limited supply", papers: [
        { wid: "W3124686", quote: "A program of laboratory studies suggests that self-control depends on a limited resource, akin to energy or strength." },
        { wid: "W2146569853", quote: "A single act of self-control causes glucose to drop below optimal levels, thereby impairing subsequent attempts at self-control." },
        { wid: "W4402300076", quote: "Recent challenges offered alternative explanations (which have largely failed) and questioned replicability (which has now been well established)." }] },
      { says: "It is not a supply that runs out", papers: [
        { wid: "W2186516452", quote: "Our results strongly challenge the idea that self-control functions as if it relies on a limited psychological or physical resource." },
        { wid: "W2152858830", quote: "the brain has both sufficient resources and resource delivery mechanisms with which to support self-control but that these resources are allocated in accordance with personal priorities" }] },
      { says: "Does self-control drop after use at all?", papers: [
        { wid: "W3119325546", quote: "Hence, preregistered analyses did not find evidence for a depletion effect." },
        { wid: "W2499154041", quote: "the size of the ego-depletion effect was small with 95% confidence intervals (CIs) that encompassed zero (d = 0.04, 95% CI [-0.07, 0.15]" },
        { wid: "W4415250348", quote: "Results consistently demonstrated significant ego depletion effects (d = 0.31 to 0.35) with minimal heterogeneity (I 2 = 0)." }] },
      { says: "Is it about what people believe?", papers: [
        { wid: "W2118108696", quote: "People who viewed the capacity for self-control as not limited did not show diminished self-control after a depleting experience." },
        { wid: "W4382601574", quote: "our results cast doubts on the claim that an individual's view of whether willpower is limited or not affects one's susceptibility to the ego-depletion effect" }] },
    ],
    differ: [
      "Two questions get mixed up: whether self-control drops after use, and why. Even a clear drop could mean that people run out, or that they choose to spend less effort.",
      "Different kinds of paper. The glucose paper of 2007 reports experiments. The 2011 reply is an argument from evolution and physiology, with new predictions to test. The 2024 paper is a review that defends the limited-supply theory.",
      "Size and planning. The two projects of 2016 (23 labs, 2,141 people) and 2021 (36 labs, 3,531 people) set out their methods in advance, so they count for more here than single small studies.",
      "Length of the tiring task. The project of 2016 used seven and a half minutes; the 2025 one used 30 to 40 minutes.",
    ],
    unknown: [
      "What a supply would physically be. Glucose is one suggestion, and it is disputed.",
      "Whether beliefs about willpower matter. The 2010 studies found that they do. A 2023 repeat of one of them with 187 people did not find it, and nor did the 36-lab project.",
      "Whether the drop after long tasks will be found again by others.",
    ],
    records: ["QJA63EJ5", "QNJTRP42", "QS3UCEIJ", "Q4QNZ3VV"],
  },
  {
    slug: "does-growth-mindset-work", library: "growth-mindset",
    question: "Does growth mindset work?",
    answer: "For school grades, very little on average. A 2022 review of 63 studies (97,672 students) found a tiny effect that was no longer significant after correcting for possible unpublished results. Some large trials do find a small gain for lower-achieving students: about 0.1 of a grade point in a US national trial. Large trials in Argentina and Indonesia found no gain in achievement or exam scores.",
    sides: [
      { says: "Little or no effect on achievement", papers: [
        { wid: "W4308060187", quote: "We conclude that apparent effects of growth mindset interventions on academic achievement are likely attributable to inadequate study design, reporting flaws, and bias." },
        { wid: "W4410037146", quote: "growth mindset interventions targeted for school‐age students, do not have much or any relevant impact in academic achievement" },
        { wid: "W3045095368", quote: "neither version of the intervention raised students’ national exam scores or aspirations for higher education levels weeks after it ended" },
        { wid: "W3044669906", quote: "Yet, I find no evidence that it affected students’ propensity to find tasks less intimidating, school climate, school performance, achievement, or post-secondary plans." }] },
      { says: "A gain for some students", papers: [
        { wid: "W2964722401", quote: "improved grades among lower-achieving students and increased overall enrolment to advanced mathematics courses in a nationally representative sample of students in secondary education in the United States" },
        { wid: "W4282843755", quote: "The intervention improved the grades of struggling students in the target class by 0.27 standard deviations, or 2.81 grade percentage points." },
        { wid: "W2789363920", quote: "Overall effects were weak for both meta-analyses. However, some results supported specific tenets of the theory, namely, that students with low socioeconomic status or who are academically at risk might benefit from mind-set interventions." },
        { wid: "W3116178148", quote: "large-scale studies, including preregistered replications and studies conducted by third parties (such as international governmental agencies), justify confidence in growth mindset research" }] },
      { says: "A broad benefit, on weaker evidence", papers: [
        { wid: "W4392863705", quote: "provide evidence of the positive impact of growth mindset interventions on students' academic achievement, motivation, engagement, resilience, and persistence" }] },
    ],
    differ: [
      "Who is counted. The US national trial set out in advance to look at lower-achieving students. An average over all students can hide a gain in one group.",
      "The quality of the studies. In the 2022 review, the six best studies together showed no significant effect. In the 2025 review of 24 randomised trials, the strongest ones found effects between −0.01 and +0.065.",
      "Who ran them. The 2022 review found larger effects in studies by authors with a financial interest in good results.",
      "The setting and the programme. The US national trial was a short online lesson, and grades changed where classmates’ norms fitted its message. In the 2022 US trial teachers gave the lessons. In Argentina, students read, wrote a letter to a classmate and posted it in class. The programme in Indonesia also taught students to manage their feelings and behaviour.",
      "Kinds of evidence. The 2024 paper is a qualitative review of documents, not a trial or a pooled analysis, so it counts for little here.",
    ],
    unknown: [
      "Who gains, and how reliably. The two US trials found gains in lower-achieving or struggling students, and the 2018 meta-analyses point the same way. The 2022 review found that no factor suggested by the theory made a significant difference, and the trial in Argentina saw little sign that any group did better.",
      "Whether the right school or teacher is needed for it to work. The US results suggest so.",
      "Whether other things change. In Indonesia, some study habits and social skills shifted even though exam scores did not.",
    ],
    records: ["QJ7YKC5O"],
  },
  {
    slug: "social-media-teen-mental-health", library: "social-media-teen-mental-health",
    question: "Does social media cause mental health problems in teens?",
    answer: "It has not been shown here. Two large reviews, of 143 and 37 studies, found a very small link between time on social media and symptoms such as anxiety and depression. Other reviews range from a clearer link to no support for harm, and a link does not show which causes which. Experiments that cut use disagree, and those here tested undergraduates or young adults, not younger teens.",
    sides: [
      { says: "A link with worse mental health, usually small", papers: [
        { wid: "W7221031988", quote: "Twelve studies examined depression outcomes (pooled r = .08, 95% CIs [0.04, 0.11]), and five studies examined anxiety (pooled r = 0.093, 95% CIs [0.059, 0.126]), showing very small linear effects." },
        { wid: "W4399969066", quote: "a positive and significant meta-correlation was found between social media use and internalizing symptoms, both for time spent (n = 2893; r, 0.08; 95% CI, 0.01 to 0.15; P = .03; I2, 57.83)" },
        { wid: "W4224326984", quote: "Overall, more TSSM was significantly associated with a higher risk of depression symptoms (OR = 1.60, 95%CI: 1.45 to 1.75) with high heterogeneity" },
        { wid: "W4410551898", quote: "reporting higher than person-level mean social media use in years 1 and 2 after baseline was associated with greater depressive symptoms in the subsequent year" },
        { wid: "W7225428345", quote: "Social media use was significantly associated with worse mental health (r = 0.308, 95%CI: 0.239–0.374, p < 0.001) with high heterogeneity" }] },
      { says: "No link, or claims of harm not supported", papers: [
        { wid: "W4403099543", quote: "Results indicated that the current pool of research is unable to support claims of harmful effects for social media use on youth internalizing disorders." },
        { wid: "W7123791431", quote: "There was no evidence that time spent on social media or gaming frequency predicted later internalizing symptoms among girls or boys." }] },
      { says: "Experiments that cut use, in older groups", papers: [
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2899535553", quote: "The limited use group showed significant reductions in loneliness and depression over three weeks compared to the control group." },
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" }] },
      { says: "A dispute about the experiments", papers: [
        { wid: "W4409639536", quote: "We argue that this conclusion is invalid due to a fundamental conceptual flaw: the review blends together methods, durations, and outcomes in ways that render the resulting findings uninterpretable while also omitting key results." }] },
    ],
    differ: [
      "How the studies were done. The 2026 review of 37 studies kept studies that followed young people over time, plus one experiment, and found links of about 0.08 to 0.09 on a scale where 1 is a perfect match. The 2024 review of 143 studies found 0.08 in young people with mental health conditions, and much the same in the general population. The 2026 review of 12 studies found 0.308, but it pools far fewer studies and they vary a great deal, so we give it less weight.",
      "Even large studies that followed children over time disagree. One of 11,876 US children found that a rise in a child’s own use came before slightly more depressive symptoms. One of 25,629 pupils in Greater Manchester found no such pattern.",
      "Who took part in the experiments. The one that found lower depression and anxiety tested 220 people aged 17 to 25 who were already distressed. The 2026 paper, with four studies of young adults, found no benefit. Many people did not keep to the limits: in its last study, close to 95% did not.",
      "How experiments are pooled. The commentary quoted here disputes a 2024 review by Christopher Ferguson, which concluded that experiments undermine the claim that cutting social media time would improve mental health. That review is not in our library. It is a different paper from the review of 46 studies quoted above.",
    ],
    unknown: [
      "Which way it runs: whether use harms mental health, whether young people who feel worse use it more, or both.",
      "What cutting use would do for younger teenagers. None of the experiments quoted here tested them.",
      "Who is most affected. One review found a stronger link with depression in girls than in boys.",
    ],
    records: ["QZXX5YSU"],
  },
  {
    slug: "screen-time-anxiety-teens", library: "social-media-teen-mental-health",
    question: "Does screen time cause anxiety in teens?",
    answer: "It has not been shown. Young people with more screen time do report more anxiety: a 2026 review pooling 17 studies found 40% higher odds. But most of that evidence measures both at the same moment. Studies that follow young people over time give weaker and mixed results, and a 2021 review of 35 of them found evidence for a link with later anxiety lacking.",
    sides: [
      { says: "More screen time goes with more anxiety", papers: [
        { wid: "W7214684264", quote: "Greater screen exposure was associated with higher odds of anxiety, supporting a graded pattern without a discrete threshold." },
        { wid: "W2896921383", quote: "Among 14- to 17-year-olds, high users of screens (7+ h/day vs. low users of 1 h/day) were more than twice as likely to ever have been diagnosed with depression (RR 2.39, 95% CI 1.54, 3.70), ever diagnosed with anxiety (RR 2.26, CI 1.59, 3.22)" },
        { wid: "W4367180642", quote: "Higher screen time was longitudinally associated with higher anxiety and depression symptoms at one-year follow-up in adolescents." }] },
      { says: "Little or no link over time, or with well-being", papers: [
        { wid: "W3139313496", quote: "evidence to support longitudinal associations between screen time and other internalising mental health symptoms, including anxiety, self-esteem, and general internalising problems, was lacking" },
        { wid: "W4409709971", quote: "Each additional hour of screen time corresponded with only a .15 increase in depression at 12 months and showed no association with anxiety at 12 months." },
        { wid: "W2934563845", quote: "We found little evidence for substantial negative associations between digital-screen engagement-measured throughout the day or particularly before bedtime-and adolescent well-being." }] },
    ],
    differ: [
      "Same moment or later. In the Australian study of 4,058 teenagers, screen time and anxiety went together when measured at the same time, and not a year later. The US study of 40,337 children aged 2 to 17 measured both at one time only.",
      "Studies over time also differ. The Canadian study of 17,174 students did find a link a year later, but its authors call the effects small. It came out after the 2021 review.",
      "How screen time was measured. The study of three countries used time diaries, and its authors say the usual self-reports are inaccurate. The Canadian study used self-reports.",
      "What was measured. Most of these papers report on anxiety. The study of three countries looked at well-being more widely, not anxiety by itself. The US study covered both well-being and diagnoses of anxiety, and its anxiety figure above is for ages 14 to 17.",
    ],
    unknown: [
      "Which comes before the other. The Australian authors suggest it may run both ways, and ask for experiments. None of the papers quoted here is a trial.",
      "Which kinds of screen use matter. The strength of the link varied by type in both the Canadian study and the 2026 review.",
    ],
    records: ["QJDK52SA", "QQLCY23K"],
  },
  {
    slug: "is-stereotype-threat-real", library: "stereotype-threat",
    question: "Is stereotype threat real?",
    answer: "If it is, it looks small in real tests. Early experiments found that reminders of a stereotype lowered scores for Black students on a verbal test and for girls and women in maths. A registered study of 2,064 Dutch students found no effect on girls, and a 2019 review puts the effect in real testing between negligible and small. This page covers only those groups, not older people or immigrants.",
    sides: [
      { says: "Reminders of a stereotype lower performance", papers: [
        { wid: "W2170594921", quote: "Women experienced smaller performance decrements than did minorities when tests were difficult: mean ds = |.36| and |.43|, respectively." },
        { wid: "W2161923363", quote: "Blacks underperformed in relation to Whites in the ability-diagnostic condition but not in the nondiagnostic condition (with Scholastic Aptitude Tests controlled)." },
        { wid: "W1979858110", quote: "It also provided initial evidence for a decrement in 10-year-old girls' mathematics performance when stereotype threat was made salient" },
        { wid: "W1979594809", quote: "a reduction in working memory capacity mediates the effect of stereotype threat on women's math performance" }] },
      { says: "A small effect, or none", papers: [
        { wid: "W2946059574", quote: "the size of the stereotype threat effect that can be experienced on tests of cognitive ability in operational scenarios such as college admissions tests and employment testing may range from negligible to small" },
        { wid: "W2914817272", quote: "Among the girls, we found neither an overall effect of stereotype threat on math performance, nor any moderated stereotype threat effects." },
        { wid: "W2113118428", quote: "Across studies, we found no evidence that the mathematics performance of school-age girls was impacted by stereotype threat." },
        { wid: "W3193898834", quote: "Model comparisons confirmed that males performed better than females, but the probability of a stereotype threat effect was infinitesimal." },
        { wid: "W2023523906", quote: "This inquiry did not have any effects on the test performance of Black, female, or other subgroups of students that were both statistically and practically significant." },
        { wid: "W2889641004", quote: "stereotype threat did not significantly impair women's inhibitory control (Experiments 1 and 2) or mathematical performance (Experiment 2)" }] },
      { says: "Disputes about the evidence", papers: [
        { wid: "W2744784989", quote: "Caution is therefore warranted both for citing Nguyen and Ryan (2008) as evidence of a meaningful stereotype threat effect and for claiming that the stereotype threat effect size is negligible based on these adjustments" },
        { wid: "W1991141478", quote: "their conservative criterion for evidence led them to overlook significant stereotype threat effects with real practical implications" }] },
      { says: "An effect, but explained differently", papers: [
        { wid: "W2095838314", quote: "Results from 4 experiments support the mere effort but not the working memory interference account." }] },
    ],
    differ: [
      "Laboratory or real test. The main analysis in the 2019 review kept only conditions likely in real testing, and found an average effect of −0.14. That is smaller than the 0.26 of the 2008 review. It also found signs of publication bias, meaning that studies that find nothing go unpublished.",
      "Which group and which test. The 1995 experiments tested Black students on a difficult verbal test. Most of the others here tested girls or women in maths. A result for one group does not carry over to another. The evidence on Black students quoted here is older and thinner than the evidence on girls in maths.",
      "Plans fixed in advance. The Dutch study was a registered report: its plan was set before the results were known. That, and its size, is why it counts for more here than the small early experiments.",
      "How the stereotype was brought to mind. The study of 931 school students tried three ways, from subtle to direct, and found no effect with any of them. The 2004 study asked about ethnicity and gender in real exams and saw no meaningful effect. A 2008 re-analysis of its numbers disagrees, and says women did better when the questions came after the test.",
    ],
    unknown: [
      "Whether the effect on Black students would show up in a large study with a plan fixed in advance. We found none in our library.",
      "Whether it appears only in very specific situations, which is one explanation the authors of the 931-student study give for finding nothing.",
      "How it would work. One account says worry takes up working memory; another says people try harder in a way that gets in the way.",
    ],
    records: ["Q74W5Q2Y", "QARXTV62", "QR7QRRB4"],
  },
];

export const topicsOfRecord = (qid: string): Topic[] => TOPICS.filter((t) => t.records.includes(qid));
