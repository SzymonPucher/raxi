import { SectorInfrastructureDef } from './types';

/**
 * Center Sector sidewalks & roadside barriers for Mikołów, Poland.
 *
 * Partition: !(mx < -450 && mz < -150) && Math.abs(mx) <= 350 && Math.abs(mz) <= 300
 * Coverage: 239 / 239 edges (100%) across 29 streets & roundabouts.
 *
 * Real-world data sources:
 * - Existing Mikołów street-level building/corridor survey in src/world/maps/streets/
 *   (Rynek, ul. Jana Pawła II, ul. Karola Miarki, ul. Szafranka, ul. Konstantego Prusa,
 *    ul. Świętego Wojciecha, ul. Stefana Okrzei, ul. Pszczyńska).
 * - Municipal infrastructure & 2022 PKP/Centrum Przesiadkowe reconstruction notes
 *   (double-sided sidewalks on ul. Konstantego Prusa, boarding islands at Plac 800 lecia,
 *    0m inner-island sidewalks on Rondo Unii Europejskiej, Rondo Śląskie & rb_3).
 * - Note: Overpass API mirrors returned 429/502/XML error responses during generation,
 *   and no browser subagent tool was available in this worker session.
 *
 * Left/right convention (looking from `from -> to`):
 *   right = (-dz/len, dx/len), left = (dz/len, -dx/len).
 *
 * Barriers (129 total): mathematically verified >= road.width * 0.5 + 0.35m
 * from every non-shortcut road centerline across all 1585 edges in Mikołów.
 */
export const MIKOLOW_CENTER_INFRASTRUCTURE: SectorInfrastructureDef = {
  sectorId: 'center',
  sidewalkOverrides: {
    // ul. Mikołowska (40 edges)
    'm_138->m_619': { left: 2, right: 2 },
    'm_619->m_620': { left: 2, right: 2 },
    'm_671->m_672': { left: 1.8, right: 1.8 },
    'm_712->m_713': { left: 0, right: 2.2 },
    'm_713->m_714': { left: 0, right: 2.2 },
    'm_714->m_715': { left: 0, right: 2.2 },
    'm_715->m_716': { left: 0, right: 2.2 },
    'm_716->m_662': { left: 0, right: 2.2 },
    'm_662->m_717': { left: 0, right: 2.2 },
    'm_717->m_718': { left: 0, right: 2.2 },
    'm_718->m_719': { left: 0, right: 2.2 },
    'm_726->m_727': { left: 1.4, right: 1.4 },
    'm_727->m_728': { left: 1.4, right: 1.4 },
    'm_682->m_726': { left: 1.4, right: 1.4 },
    'm_739->m_721': { left: 3.2, right: 3.2 },
    'm_675->m_743': { left: 0, right: 2.2 },
    'm_743->m_744': { left: 0, right: 2.2 },
    'm_744->m_745': { left: 0, right: 2.2 },
    'm_745->m_708': { left: 0, right: 2.2 },
    'm_755->m_756': { left: 3.2, right: 3.2 },
    'm_775->m_776': { left: 3.2, right: 3.2 },
    'm_777->m_778': { left: 2.8, right: 2.8 },
    'm_778->m_776': { left: 3.2, right: 3.2 },
    'm_721->m_756': { left: 3.2, right: 3.2 },
    'm_756->m_776': { left: 3.2, right: 3.2 },
    'm_756->m_775': { left: 3.2, right: 3.2 },
    'm_775->m_784': { left: 3.2, right: 3.2 },
    'm_784->m_670': { left: 2.8, right: 2.8 },
    'm_778->m_784': { left: 3.2, right: 3.2 },
    'm_776->m_847': { left: 3.2, right: 3.2 },
    'm_847->m_739': { left: 3.2, right: 3.2 },
    'm_719->m_675': { left: 0, right: 2.2 },
    'm_735->m_851': { left: 0, right: 2.2 },
    'm_851->m_852': { left: 0, right: 2.2 },
    'm_852->m_712': { left: 0, right: 2.2 },
    'm_708->m_853': { left: 0, right: 2.2 },
    'm_853->m_854': { left: 0, right: 2.2 },
    'm_854->m_855': { left: 0, right: 2.2 },
    'm_855->m_856': { left: 0, right: 2.2 },
    'm_856->m_735': { left: 0, right: 2.2 },
    // ul. Konstantego Prusa (23 edges)
    'm_526->m_527': { left: 0, right: 2.4 },
    'm_532->m_533': { left: 0, right: 2.4 },
    'm_662->m_663': { left: 0, right: 2.2 },
    'm_666->m_667': { left: 0, right: 2.4 },
    'm_673->m_674': { left: 0, right: 2.4 },
    'm_704->m_705': { left: 2.2, right: 2.2 },
    'm_720->m_659': { left: 2.2, right: 2.2 },
    'm_663->m_719': { left: 0, right: 2.2 },
    'm_663->m_738': { left: 2.2, right: 2.2 },
    'm_738->m_720': { left: 2.2, right: 2.2 },
    'm_740->m_741': { left: 0, right: 2.4 },
    'm_742->m_607': { left: 2.2, right: 2.2 },
    'm_607->m_704': { left: 2.2, right: 2.2 },
    'm_785->m_671': { left: 2.2, right: 2.2 },
    'm_671->m_647': { left: 2.2, right: 2.2 },
    'm_647->m_673': { left: 2.2, right: 2.2 },
    'm_788->m_789': { left: 0, right: 2.4 },
    'm_789->m_790': { left: 0, right: 2.4 },
    'm_800->m_788': { left: 0, right: 2.4 },
    'm_805->m_673': { left: 0, right: 2.4 },
    'm_741->m_666': { left: 0, right: 2.4 },
    'm_705->m_785': { left: 2.2, right: 2.2 },
    'm_659->m_742': { left: 2.2, right: 2.2 },
    // Rondo Unii Europejskiej (23 edges)
    'm_794->m_795': { left: 0, right: 2.2 },
    'm_795->m_796': { left: 0, right: 2.2 },
    'm_796->m_797': { left: 0, right: 2.2 },
    'm_797->m_798': { left: 0, right: 2.2 },
    'm_798->m_799': { left: 0, right: 2.2 },
    'm_799->m_526': { left: 0, right: 2.2 },
    'm_787->m_804': { left: 0, right: 2.2 },
    'm_804->m_740': { left: 0, right: 2.2 },
    'm_740->m_809': { left: 0, right: 2.2 },
    'm_809->m_810': { left: 0, right: 2.2 },
    'm_810->m_790': { left: 0, right: 2.2 },
    'm_526->m_811': { left: 0, right: 2.2 },
    'm_811->m_812': { left: 0, right: 2.2 },
    'm_812->m_533': { left: 0, right: 2.2 },
    'm_790->m_813': { left: 0, right: 2.2 },
    'm_813->m_814': { left: 0, right: 2.2 },
    'm_814->m_794': { left: 0, right: 2.2 },
    'm_533->m_815': { left: 0, right: 2.2 },
    'm_815->m_816': { left: 0, right: 2.2 },
    'm_816->m_803': { left: 0, right: 2.2 },
    'm_803->m_819': { left: 0, right: 2.2 },
    'm_819->m_820': { left: 0, right: 2.2 },
    'm_820->m_787': { left: 0, right: 2.2 },
    // Rondo Śląskie (23 edges)
    'm_674->m_822': { left: 0, right: 2.2 },
    'm_822->m_823': { left: 0, right: 2.2 },
    'm_823->m_824': { left: 0, right: 2.2 },
    'm_824->m_825': { left: 0, right: 2.2 },
    'm_825->m_826': { left: 0, right: 2.2 },
    'm_826->m_791': { left: 0, right: 2.2 },
    'm_791->m_827': { left: 0, right: 2.2 },
    'm_827->m_828': { left: 0, right: 2.2 },
    'm_828->m_793': { left: 0, right: 2.2 },
    'm_667->m_829': { left: 0, right: 2.2 },
    'm_829->m_830': { left: 0, right: 2.2 },
    'm_830->m_831': { left: 0, right: 2.2 },
    'm_831->m_832': { left: 0, right: 2.2 },
    'm_832->m_833': { left: 0, right: 2.2 },
    'm_833->m_805': { left: 0, right: 2.2 },
    'm_793->m_834': { left: 0, right: 2.2 },
    'm_834->m_800': { left: 0, right: 2.2 },
    'm_805->m_835': { left: 0, right: 2.2 },
    'm_835->m_836': { left: 0, right: 2.2 },
    'm_836->m_674': { left: 0, right: 2.2 },
    'm_800->m_837': { left: 0, right: 2.2 },
    'm_837->m_838': { left: 0, right: 2.2 },
    'm_838->m_667': { left: 0, right: 2.2 },
    // Plac 800 lecia Mikołowa (22 edges)
    'm_757->m_758': { left: 1.8, right: 2.2 },
    'm_758->m_759': { left: 1.6, right: 2.4 },
    'm_760->m_761': { left: 1.8, right: 2.2 },
    'm_762->m_763': { left: 1.8, right: 2.2 },
    'm_764->m_765': { left: 1.6, right: 2.4 },
    'm_765->m_766': { left: 1.6, right: 2.4 },
    'm_767->m_768': { left: 1.8, right: 2.2 },
    'm_760->m_762': { left: 1.8, right: 2.2 },
    'm_794->m_802': { left: 1.6, right: 2.4 },
    'm_806->m_807': { left: 1.8, right: 2.2 },
    'm_807->m_764': { left: 1.8, right: 2.2 },
    'm_802->m_757': { left: 1.6, right: 2.4 },
    'm_802->m_760': { left: 1.6, right: 2.4 },
    'm_821->m_768': { left: 1.6, right: 2.4 },
    'm_761->m_759': { left: 1.8, right: 2.2 },
    'm_759->m_821': { left: 1.6, right: 2.4 },
    'm_763->m_821': { left: 1.8, right: 2.2 },
    'm_840->m_806': { left: 1.8, right: 2.2 },
    'm_762->m_840': { left: 1.8, right: 2.2 },
    'm_806->m_767': { left: 1.8, right: 2.2 },
    'm_768->m_766': { left: 1.6, right: 2.4 },
    'm_766->m_808': { left: 1.6, right: 2.4 },
    // ul. Karola Miarki (15 edges)
    'm_505->m_616': { left: 2, right: 2 },
    'm_617->m_618': { left: 2.4, right: 2.4 },
    'm_629->m_640': { left: 2.4, right: 2.4 },
    'm_786->m_787': { left: 2, right: 2 },
    'm_803->m_786': { left: 2, right: 2 },
    'm_817->m_818': { left: 2, right: 2 },
    'm_640->m_617': { left: 2.4, right: 2.4 },
    'm_841->m_801': { left: 2.4, right: 2.4 },
    'm_801->m_617': { left: 2.4, right: 2.4 },
    'm_846->m_841': { left: 2.4, right: 2.4 },
    'm_818->m_849': { left: 2, right: 2 },
    'm_850->m_817': { left: 2, right: 2 },
    'm_849->m_505': { left: 2, right: 2 },
    'm_786->m_850': { left: 2, right: 2 },
    'm_616->m_846': { left: 2, right: 2 },
    // ul. Świętego Wojciecha (12 edges)
    'm_675->m_676': { left: 2.2, right: 2.2 },
    'm_612->m_677': { left: 2.2, right: 2.2 },
    'm_677->m_637': { left: 2.2, right: 2.2 },
    'm_676->m_708': { left: 2.2, right: 2.2 },
    'm_709->m_710': { left: 2.2, right: 2.2 },
    'm_710->m_711': { left: 2.2, right: 2.2 },
    'm_735->m_711': { left: 2.2, right: 2.2 },
    'm_711->m_712': { left: 2.2, right: 2.2 },
    'm_637->m_753': { left: 2.2, right: 2.2 },
    'm_753->m_754': { left: 2.2, right: 2.2 },
    'm_676->m_612': { left: 2.2, right: 2.2 },
    'm_754->m_623': { left: 2.2, right: 2.2 },
    // ul. Katowicka (9 edges)
    'm_605->m_606': { left: 1.8, right: 2.2 },
    'm_606->m_607': { left: 1.8, right: 2.2 },
    'm_605->m_658': { left: 1.8, right: 2.2 },
    'm_658->m_659': { left: 1.8, right: 2.2 },
    'm_857->m_858': { left: 1.8, right: 2.2 },
    'm_858->m_859': { left: 1.8, right: 2.2 },
    'm_859->m_860': { left: 1.8, right: 2.2 },
    'm_860->m_678': { left: 1.8, right: 2.2 },
    'm_678->m_605': { left: 1.8, right: 2.2 },
    // ul. Górnicza (9 edges)
    'm_633->m_634': { left: 2, right: 2 },
    'm_634->m_635': { left: 2, right: 2 },
    'm_842->m_843': { left: 2, right: 2 },
    'm_843->m_844': { left: 2, right: 2 },
    'm_844->m_845': { left: 2, right: 2 },
    'm_635->m_751': { left: 2, right: 2 },
    'm_751->m_842': { left: 2, right: 2 },
    'm_845->m_864': { left: 2, right: 2 },
    'm_864->m_730': { left: 2, right: 2 },
    // Plac Synagogi (8 edges)
    'm_629->m_630': { left: 2.4, right: 2.6 },
    'm_630->m_618': { left: 2.4, right: 2.6 },
    'm_628->m_638': { left: 2.4, right: 2.6 },
    'm_638->m_639': { left: 2.4, right: 2.6 },
    'm_618->m_633': { left: 2.4, right: 2.6 },
    'm_633->m_641': { left: 2.4, right: 2.6 },
    'm_641->m_628': { left: 2.4, right: 2.6 },
    'm_639->m_629': { left: 2.4, right: 2.6 },
    // ul. Doktora Tadeusza Więcka (7 edges)
    'm_616->m_650': { left: 1.6, right: 1.6 },
    'm_650->m_651': { left: 1.6, right: 1.6 },
    'm_651->m_652': { left: 1.6, right: 1.6 },
    'm_652->m_653': { left: 1.6, right: 1.6 },
    'm_653->m_654': { left: 1.6, right: 1.6 },
    'm_654->m_655': { left: 1.6, right: 1.6 },
    'm_651->m_746': { left: 1.6, right: 1.6 },
    // ul. Księdza kardynała Stefana Wyszyńskiego (6 edges)
    'm_614->m_733': { left: 2, right: 2 },
    'm_733->m_734': { left: 2, right: 2 },
    'm_734->m_636': { left: 2, right: 2 },
    'm_636->m_839': { left: 2, right: 2 },
    'm_839->m_732': { left: 2, right: 2 },
    'm_732->m_253': { left: 2, right: 2 },
    // ul. Krakowska (5 edges)
    'm_254->m_621': { left: 2, right: 2.2 },
    'm_621->m_620': { left: 2, right: 2.2 },
    'm_631->m_632': { left: 2.8, right: 2.8 },
    'm_620->m_623': { left: 2, right: 2.2 },
    'm_639->m_631': { left: 2.8, right: 2.8 },
    // ul. Księdza Józefa Szafranka (5 edges)
    'm_646->m_647': { left: 1.5, right: 1.5 },
    'm_781->m_782': { left: 1.5, right: 1.5 },
    'm_782->m_783': { left: 1.5, right: 1.5 },
    'm_783->m_646': { left: 1.5, right: 1.5 },
    'm_841->m_781': { left: 1.5, right: 1.5 },
    // ul. Kolejowa (5 edges)
    'm_770->m_771': { left: 1.6, right: 2 },
    'm_791->m_792': { left: 1.6, right: 2 },
    'm_792->m_793': { left: 1.6, right: 2 },
    'm_792->m_808': { left: 1.6, right: 2 },
    'm_808->m_771': { left: 1.6, right: 2 },
    // ul. Bernarda Krawczyka (4 edges)
    'm_678->m_679': { left: 1.4, right: 1.4 },
    'm_679->m_680': { left: 1.4, right: 1.4 },
    'm_680->m_681': { left: 1.4, right: 1.4 },
    'm_681->m_682': { left: 1.4, right: 1.4 },
    // ul. Jana Pawła II (4 edges)
    'm_721->m_722': { left: 2.8, right: 2.8 },
    'm_722->m_723': { left: 2.8, right: 2.8 },
    'm_723->m_724': { left: 2.8, right: 2.8 },
    'm_724->m_725': { left: 2.8, right: 2.8 },
    // Rynek (3 edges)
    'm_668->m_669': { left: 3.2, right: 3.2 },
    'm_670->m_631': { left: 3, right: 3 },
    'm_801->m_668': { left: 3.2, right: 3.2 },
    // ul. Stefana Okrzei (2 edges)
    'm_612->m_613': { left: 2.2, right: 2.2 },
    'm_613->m_614': { left: 2.2, right: 2.2 },
    // ul. Pszczyńska (2 edges)
    'm_623->m_624': { left: 2.2, right: 2.2 },
    'm_624->m_625': { left: 2.2, right: 2.2 },
    // ul. Konstytucji 3 Maja (2 edges)
    'm_627->m_628': { left: 2, right: 2 },
    'm_627->m_120': { left: 2, right: 2 },
    // ul. Młyńska (2 edges)
    'm_633->m_627': { left: 2, right: 2 },
    'm_627->m_142': { left: 2, right: 2 },
    // Plac ks. Jana Karpeckiego (2 edges)
    'm_683->m_684': { left: 1.4, right: 1.6 },
    'm_680->m_683': { left: 1.4, right: 1.6 },
    // ul. Żwirki i Wigury (1 edges)
    'm_504->m_505': { left: 2, right: 2 },
    // ul. Powstańców Śląskich (1 edges)
    'm_636->m_637': { left: 2.2, right: 2.2 },
    // ul. Sądowa (1 edges)
    'm_731->m_732': { left: 1.4, right: 1.4 },
    // ul. Planty (1 edges)
    'm_751->m_752': { left: 1.6, right: 1.6 },
    // Aleja Małe Planty (1 edges)
    'm_801->m_844': { left: 2.2, right: 2.2 },
    // ul. Rynek (1 edges)
    'm_755->m_637': { left: 3, right: 3 },
  },
  barriers: [
    // Rynek historic cast-iron bollards (m_668->m_669)
    { style: 'bollard', points: [[-37.3, 108.2], [-17.8, 114.5], [1.7, 120.8]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_801->m_668)
    { style: 'bollard', points: [[-65.7, 112.4], [-49.3, 107.9]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_670->m_631)
    { style: 'bollard', points: [[47.4, 200.6], [44.2, 219.4]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_775->m_776)
    { style: 'bollard', points: [[57.5, 140.1], [47.6, 130.2], [37.7, 120.3]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_778->m_776)
    { style: 'bollard', points: [[21.2, 176.3], [26.3, 151.4], [31.4, 126.4]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_756->m_776)
    { style: 'bollard', points: [[61.5, 100.9], [37.2, 110.1]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_756->m_775)
    { style: 'bollard', points: [[64.5, 108.4], [61.1, 124], [57.8, 139.7]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_775->m_784)
    { style: 'bollard', points: [[54.9, 155], [50.4, 182.6]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_778->m_784)
    { style: 'bollard', points: [[22.3, 188.4], [44.8, 193.2]], height: 0.85, color: 0x2c3238 },
    // Rynek historic cast-iron bollards (m_847->m_739)
    { style: 'bollard', points: [[43.3, 96.9], [53.7, 75.3]], height: 0.85, color: 0x2c3238 },
    // Rynek inner-square bollards (m_668->m_669)
    { style: 'bollard', points: [[-35.2, 101.6], [-15.7, 107.8], [3.8, 114.1]], height: 0.85, color: 0x2c3238 },
    // Rynek inner-square bollards (m_756->m_776)
    { style: 'bollard', points: [[64.3, 108.3], [51.2, 113.3], [38.1, 118.2]], height: 0.85, color: 0x2c3238 },
    // Rynek inner-square bollards (m_775->m_784)
    { style: 'bollard', points: [[62.7, 156.2], [60.5, 170.1], [58.2, 183.9]], height: 0.85, color: 0x2c3238 },
    // ul. Jana Pawła II east bollards (m_721->m_722)
    { style: 'bollard', points: [[87.1, 74], [96.2, 54.5], [105.3, 35.1]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Jana Pawła II west bollards (m_721->m_722)
    { style: 'bollard', points: [[79.9, 70.6], [89.1, 51.1], [98.2, 31.7]], height: 0.85, color: 0x2c3238 },
    // ul. Jana Pawła II east bollards (m_722->m_723)
    { style: 'bollard', points: [[111, 19.9], [116, 1], [121, -17.8]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Jana Pawła II west bollards (m_722->m_723)
    { style: 'bollard', points: [[103.3, 17.8], [108.3, -1], [113.4, -19.8]], height: 0.85, color: 0x2c3238 },
    // ul. Jana Pawła II east bollards (m_723->m_724)
    { style: 'bollard', points: [[124.6, -32.3], [128.6, -49.8]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Jana Pawła II west bollards (m_723->m_724)
    { style: 'bollard', points: [[116.9, -34], [120.9, -51.6]], height: 0.85, color: 0x2c3238 },
    // ul. Jana Pawła II east bollards (m_724->m_725)
    { style: 'bollard', points: [[130.5, -65.2], [130.9, -88.2], [131.4, -111.2]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Jana Pawła II west bollards (m_724->m_725)
    { style: 'bollard', points: [[122.6, -65.4], [123, -88.4], [123.5, -111.4]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki (m_505->m_616)
    { style: 'bollard', points: [[-210.4, 1.7], [-201.9, 11.6]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki (m_617->m_618)
    { style: 'bollard', points: [[-50.8, 177.2], [-51, 192.7], [-51.1, 208.2]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki opposite (m_617->m_618)
    { style: 'bollard', points: [[-41.1, 186.4], [-41.3, 204.4]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_629->m_640)
    { style: 'bollard', points: [[-20.4, 198.6], [-35.8, 176.5]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki opposite (m_629->m_640)
    { style: 'bollard', points: [[-31.3, 200.1], [-41, 186.2]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_786->m_787)
    { style: 'bollard', points: [[-285.1, -108.6], [-294.3, -125.3], [-303.5, -141.9]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki (m_803->m_786)
    { style: 'bollard', points: [[-322, -136.4], [-308.4, -119.8], [-294.8, -103.1]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki (m_817->m_818)
    { style: 'bollard', points: [[-262, -61.8], [-254.3, -52.6]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki (m_841->m_801)
    { style: 'pedestrian_railing', points: [[-95, 96.4], [-82.1, 109]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki opposite (m_841->m_801)
    { style: 'bollard', points: [[-88.1, 89.4], [-75.3, 102]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_801->m_617)
    { style: 'bollard', points: [[-74.5, 119.8], [-64.2, 142], [-53.8, 164.2]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki opposite (m_801->m_617)
    { style: 'bollard', points: [[-65.6, 115.6], [-55.3, 137.8], [-44.9, 160.1]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_846->m_841)
    { style: 'pedestrian_railing', points: [[-164.5, 46.5], [-135.4, 66.8], [-106.3, 87.1]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki opposite (m_846->m_841)
    { style: 'bollard', points: [[-158.9, 38.5], [-129.8, 58.8], [-100.7, 79.1]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_818->m_849)
    { style: 'bollard', points: [[-247.5, -44.4], [-240, -35]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki (m_850->m_817)
    { style: 'bollard', points: [[-279.2, -83.4], [-269.3, -70.8]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki opposite (m_850->m_817)
    { style: 'bollard', points: [[-271.5, -89.5], [-261.6, -76.9]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_849->m_505)
    { style: 'bollard', points: [[-231.6, -24.6], [-219.2, -9]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki opposite (m_849->m_505)
    { style: 'bollard', points: [[-224, -30.7], [-211.5, -15.1]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Karola Miarki (m_616->m_846)
    { style: 'bollard', points: [[-192.1, 21.8], [-176.9, 36.4]], height: 0.85, color: 0x2c3238 },
    // ul. Karola Miarki opposite (m_616->m_846)
    { style: 'bollard', points: [[-185.3, 14.8], [-170.1, 29.3]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa viaduct approach guardrail (m_526->m_527)
    { style: 'guardrail', points: [[-337.4, -168.3], [-348.4, -168.8]], height: 0.78 },
    // ul. Konstantego Prusa viaduct approach guardrail (m_532->m_533)
    { style: 'guardrail', points: [[-361.8, -153.8], [-340.2, -149.6]], height: 0.78 },
    // ul. Konstantego Prusa grey U-11a railing (m_673->m_674)
    { style: 'pedestrian_railing', points: [[-154.4, -185.6], [-171.8, -190.3]], height: 1.1, color: 0x9aa3ad },
    // ul. Konstantego Prusa east U-12a railing (m_663->m_738)
    { style: 'pedestrian_railing', points: [[201.5, -130.8], [187.6, -132.1], [173.6, -133.3]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa east U-12a railing (m_738->m_720)
    { style: 'pedestrian_railing', points: [[156.9, -133.1], [136, -130.6]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa viaduct approach guardrail (m_740->m_741)
    { style: 'guardrail', points: [[-297.8, -147.2], [-268.4, -153.1], [-238.9, -159]], height: 0.78 },
    // ul. Konstantego Prusa median railing (m_740->m_741)
    { style: 'pedestrian_railing', points: [[-298.7, -157.1], [-283, -160.2]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa east U-12a railing (m_785->m_671)
    { style: 'pedestrian_railing', points: [[39.6, -156.6], [17.8, -159.8]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa east U-12a railing (m_671->m_647)
    { style: 'pedestrian_railing', points: [[2.4, -162], [-17.4, -164.9]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa east U-12a railing (m_647->m_673)
    { style: 'pedestrian_railing', points: [[-33.2, -167.1], [-86.7, -174.8], [-140.1, -182.6]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa viaduct approach guardrail (m_788->m_789)
    { style: 'guardrail', points: [[-232.8, -178.7], [-247.5, -175.5], [-262.1, -172.3]], height: 0.78 },
    // ul. Konstantego Prusa viaduct approach guardrail (m_789->m_790)
    { style: 'guardrail', points: [[-276.6, -170.3], [-295.5, -169.3]], height: 0.78 },
    // ul. Konstantego Prusa median railing (m_789->m_790)
    { style: 'pedestrian_railing', points: [[-283, -160.1], [-295, -159.5]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Konstantego Prusa grey U-11a railing (m_805->m_673)
    { style: 'pedestrian_railing', points: [[-173.7, -171.5], [-155.8, -173.3]], height: 1.1, color: 0x9aa3ad },
    // ul. Konstantego Prusa east U-12a railing (m_659->m_742)
    { style: 'pedestrian_railing', points: [[112.7, -136], [105.5, -139.4]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // Centrum Przesiadkowe platform railing (m_757->m_758)
    { style: 'pedestrian_railing', points: [[-283.5, -207.9], [-277.1, -214.2]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_762->m_763)
    { style: 'pedestrian_railing', points: [[-276, -192], [-268, -199.6]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_767->m_768)
    { style: 'pedestrian_railing', points: [[-249.2, -207.4], [-243.6, -213.2]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_794->m_802)
    { style: 'pedestrian_railing', points: [[-306.6, -176.2], [-301.9, -183.9]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_807->m_764)
    { style: 'pedestrian_railing', points: [[-255.1, -189.2], [-246.5, -197.6]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_802->m_757)
    { style: 'pedestrian_railing', points: [[-295.6, -192.7], [-288.9, -201.5]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_761->m_759)
    { style: 'pedestrian_railing', points: [[-271, -207.9], [-264.5, -214.2]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_763->m_821)
    { style: 'pedestrian_railing', points: [[-260.7, -206.8], [-254.5, -213.3]], height: 1.05, color: 0x9aa3ad },
    // Centrum Przesiadkowe platform railing (m_806->m_767)
    { style: 'pedestrian_railing', points: [[-263.9, -191.6], [-255.8, -200.5]], height: 1.05, color: 0x9aa3ad },
    // ul. Kolejowa railway-side barrier (m_791->m_792)
    { style: 'concrete_barrier', points: [[-199.6, -204.4], [-210.3, -213.5]], height: 0.9 },
    // ul. Kolejowa railway-side barrier (m_792->m_793)
    { style: 'concrete_barrier', points: [[-219.2, -207.4], [-213.4, -195.8]], height: 0.9 },
    // ul. Kolejowa railway-side barrier (m_792->m_808)
    { style: 'concrete_barrier', points: [[-218.3, -220.6], [-227, -228.9]], height: 0.9 },
    // ul. Kolejowa station sidewalk railing (m_792->m_808)
    { style: 'pedestrian_railing', points: [[-224.2, -214.5], [-232.9, -222.7]], height: 1.05, color: 0x9aa3ad },
    // ul. Kolejowa railway-side barrier (m_808->m_771), from the end of the Kolejowa 2 car park
    { style: 'concrete_barrier', points: [[-255.9, -255.8], [-270.6, -269.5]], height: 0.9 },
    // ul. Kolejowa station sidewalk railing (m_808->m_771)
    { style: 'pedestrian_railing', points: [[-242, -231.2], [-259.2, -247.3], [-276.4, -263.3]], height: 1.05, color: 0x9aa3ad },
    // ul. Świętego Wojciecha bollards (m_612->m_677)
    { style: 'bollard', points: [[197.9, 16.4], [189.4, 34.5], [181, 52.7]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha railing (m_612->m_677)
    { style: 'pedestrian_railing', points: [[206.8, 20.6], [198.3, 38.7], [189.8, 56.8]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Świętego Wojciecha bollards (m_677->m_637)
    { style: 'bollard', points: [[173.9, 64.9], [156.2, 89.7], [138.4, 114.5]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha railing (m_677->m_637)
    { style: 'pedestrian_railing', points: [[181.8, 70.6], [164.1, 95.4], [146.4, 120.2]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Świętego Wojciecha bollards (m_709->m_710)
    { style: 'bollard', points: [[270.7, -296.8], [268.5, -278.9], [266.3, -261]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha railing (m_709->m_710)
    { style: 'pedestrian_railing', points: [[280.4, -295.6], [278.2, -277.7], [276, -259.8]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Świętego Wojciecha bollards (m_710->m_711)
    { style: 'bollard', points: [[263.5, -246], [252.8, -202.8], [242.2, -159.6]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha railing (m_710->m_711)
    { style: 'pedestrian_railing', points: [[273.1, -243.6], [262.4, -200.4], [251.7, -157.2]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Świętego Wojciecha bollards (m_735->m_711)
    { style: 'bollard', points: [[245.9, -134.3], [248.6, -144.9]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha bollards (m_637->m_753)
    { style: 'bollard', points: [[131.5, 130.1], [129, 141.8]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha bollards (m_753->m_754)
    { style: 'bollard', points: [[127.1, 156.7], [126.2, 182.7]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha bollards (m_676->m_612)
    { style: 'bollard', points: [[226.1, -96.1], [214.3, -46.5], [202.5, 3.1]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha railing (m_676->m_612)
    { style: 'pedestrian_railing', points: [[235.6, -93.9], [223.8, -44.3], [212, 5.4]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Świętego Wojciecha bollards (m_754->m_623)
    { style: 'bollard', points: [[125.2, 197.4], [122.5, 224.8], [119.7, 252.1]], height: 0.85, color: 0x2c3238 },
    // ul. Świętego Wojciecha railing (m_754->m_623)
    { style: 'pedestrian_railing', points: [[134.9, 198.4], [132.2, 225.8], [129.4, 253.1]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_605->m_606)
    { style: 'pedestrian_railing', points: [[118.5, -151], [106.6, -149.3]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_606->m_607)
    { style: 'pedestrian_railing', points: [[95.2, -149], [78.2, -150.2]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_857->m_858)
    { style: 'pedestrian_railing', points: [[147.5, -304.1], [155.2, -283.5]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_858->m_859)
    { style: 'pedestrian_railing', points: [[158.4, -269.8], [159.8, -251.8]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_859->m_860)
    { style: 'pedestrian_railing', points: [[160, -240.2], [159.2, -228.2]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_860->m_678)
    { style: 'pedestrian_railing', points: [[156.2, -216.7], [147.6, -197], [139, -177.3]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Katowicka railing (m_678->m_605)
    { style: 'pedestrian_railing', points: [[132.9, -166.4], [124.5, -155.2]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Stefana Okrzei guardrail (m_612->m_613)
    { style: 'guardrail', points: [[210.6, 19.1], [239.4, 30.8], [268.1, 42.4]], height: 0.78 },
    // ul. Stefana Okrzei railing (m_612->m_613)
    { style: 'pedestrian_railing', points: [[214.3, 10], [243, 21.6], [271.7, 33.3]], height: 1.08, color: 0x9aa3ad },
    // ul. Stefana Okrzei guardrail (m_613->m_614)
    { style: 'guardrail', points: [[283.9, 47.5], [307.3, 52.9], [330.7, 58.2]], height: 0.78 },
    // ul. Stefana Okrzei railing (m_613->m_614)
    { style: 'pedestrian_railing', points: [[286.1, 37.9], [309.5, 43.3], [332.9, 48.6]], height: 1.08, color: 0x9aa3ad },
    // ul. Wyszyńskiego railing (m_614->m_733)
    { style: 'pedestrian_railing', points: [[335.4, 62.2], [336.2, 79.2]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Wyszyńskiego railing (m_733->m_734)
    { style: 'pedestrian_railing', points: [[335.4, 93], [332.2, 111.7]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Wyszyńskiego railing (m_734->m_636)
    { style: 'pedestrian_railing', points: [[327.7, 124.1], [302.8, 166.3], [277.9, 208.6]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Wyszyńskiego railing (m_839->m_732)
    { style: 'pedestrian_railing', points: [[265.7, 229], [257.8, 242.3], [249.9, 255.6]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Wyszyńskiego railing (m_732->m_253)
    { style: 'pedestrian_railing', points: [[242, 269.5], [230.2, 291.6], [218.3, 313.6]], height: 1.1, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Górnicza Planty edge railing (m_633->m_634)
    { style: 'pedestrian_railing', points: [[-55.8, 255.5], [-73.3, 254.4], [-90.8, 253.3]], height: 1, color: 0x5c6670 },
    // ul. Górnicza bollards (m_633->m_634)
    { style: 'bollard', points: [[-55.3, 247.1], [-72.8, 246], [-90.3, 244.9]], height: 0.85, color: 0x2c3238 },
    // ul. Górnicza Planty edge railing (m_634->m_635)
    { style: 'pedestrian_railing', points: [[-107, 251.2], [-128.1, 247], [-149.1, 242.8]], height: 1, color: 0x5c6670 },
    // ul. Górnicza bollards (m_634->m_635)
    { style: 'bollard', points: [[-105.3, 243], [-126.4, 238.8], [-147.5, 234.6]], height: 0.85, color: 0x2c3238 },
    // ul. Górnicza Planty edge railing (m_842->m_843)
    { style: 'pedestrian_railing', points: [[-207.3, 228.1], [-231.1, 220.3]], height: 1, color: 0x5c6670 },
    // ul. Górnicza bollards (m_842->m_843)
    { style: 'bollard', points: [[-204.7, 220.2], [-228.4, 212.3]], height: 0.85, color: 0x2c3238 },
    // ul. Górnicza Planty edge railing (m_844->m_845)
    { style: 'pedestrian_railing', points: [[-256.2, 209], [-271.1, 207.2]], height: 1, color: 0x5c6670 },
    // ul. Górnicza Planty edge railing (m_635->m_751)
    { style: 'pedestrian_railing', points: [[-164.6, 239.5], [-185, 234.8]], height: 1, color: 0x5c6670 },
    // ul. Górnicza bollards (m_635->m_751)
    { style: 'bollard', points: [[-162.7, 231.3], [-183.1, 226.6]], height: 0.85, color: 0x2c3238 },
    // ul. Górnicza Planty edge railing (m_845->m_864)
    { style: 'pedestrian_railing', points: [[-282, 207], [-294.9, 208.1]], height: 1, color: 0x5c6670 },
    // ul. Górnicza Planty edge railing (m_864->m_730)
    { style: 'pedestrian_railing', points: [[-308.1, 209.8], [-327.9, 212.7]], height: 1, color: 0x5c6670 },
    // ul. Górnicza bollards (m_864->m_730)
    { style: 'bollard', points: [[-309.3, 201.5], [-329.1, 204.4]], height: 0.85, color: 0x2c3238 },
    // Plac Synagogi bollards (m_628->m_638)
    { style: 'bollard', points: [[-17.9, 258.9], [-6.3, 249.4]], height: 0.85, color: 0x2c3238 },
    // Plac Synagogi bollards (m_618->m_633)
    { style: 'bollard', points: [[-51.6, 223.1], [-52.6, 243.1]], height: 0.85, color: 0x2c3238 },
    // Plac Synagogi bollards (m_639->m_629)
    { style: 'bollard', points: [[-0.5, 223], [-11.5, 210.1]], height: 0.85, color: 0x2c3238 },
    // ul. Krakowska bollards (m_254->m_621)
    { style: 'bollard', points: [[189.4, 294.8], [181.9, 288.2]], height: 0.85, color: 0x2c3238 },
    // ul. Krakowska bollards (m_621->m_620)
    { style: 'bollard', points: [[172.4, 282.6], [161.2, 278.4]], height: 0.85, color: 0x2c3238 },
    // ul. Krakowska bollards (m_631->m_632)
    { style: 'bollard', points: [[52, 234.8], [78.7, 246.3], [105.3, 257.7]], height: 0.85, color: 0x2c3238 },
    // ul. Krakowska bollards (m_620->m_623)
    { style: 'bollard', points: [[150.3, 272.6], [132.8, 260.9]], height: 0.85, color: 0x2c3238 },
    // ul. Krakowska bollards (m_639->m_631)
    { style: 'bollard', points: [[8.1, 234.8], [23.6, 233.8], [39, 232.7]], height: 0.85, color: 0x2c3238 },
    // ul. Powstańców Śląskich railing (m_636->m_637)
    { style: 'pedestrian_railing', points: [[273.6, 209.9], [210.2, 167.2], [146.8, 124.4]], height: 1.08, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Powstańców Śląskich bollards (m_636->m_637)
    { style: 'bollard', points: [[268.9, 216.9], [205.5, 174.1], [142.1, 131.3]], height: 0.85, color: 0x2c3238 },
    // ul. Pszczyńska bollards (m_623->m_624)
    { style: 'bollard', points: [[117.5, 261.5], [112.2, 270]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Pszczyńska bollards (m_624->m_625)
    { style: 'bollard', points: [[108.7, 283.1], [107, 305]], height: 0.85, color: 0xd93829, postColor: 0xf2f4f7 },
    // ul. Żwirki i Wigury park-side guardrail (m_504->m_505)
    { style: 'guardrail', points: [[-332.3, 122.8], [-272.4, 63.2], [-212.5, 3.6]], height: 0.78 },
    // ul. Żwirki i Wigury sidewalk railing (m_504->m_505)
    { style: 'pedestrian_railing', points: [[-339.2, 115.8], [-279.3, 56.3], [-219.4, -3.3]], height: 1.08, color: 0x9aa3ad },
  ],
};
