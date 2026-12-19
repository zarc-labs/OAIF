# Global SDV coverage and stakeholder research — 2026-12-18

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. Baseline: `137acf3e48909e7358d67c39a6dcac450829040c` (OAIF main). Existing 90 requirement candidates, 16 draft contract identities, 20 draft specifications and 23 planning families remain unchanged. Current product authority remains ZARC pending approved cutover. No rights, trademark, normative admission, production qualification or release authorization is implied.
The figures above describe the baseline revision this record names and the requirement-candidate architecture it measured; they are not counts of the tree that now carries this file, which was restructured by the 2.0.0 clean sheet.

## Purpose and evidence policy

OAIF must accommodate multiple proprietary and open architectures without copying proprietary interfaces or requiring a vendor runtime. A coverage obligation is a research/design candidate, not an accepted requirement or proof that a new interface is necessary. `coverage-obligations.csv` contains 80 review proposals (20 NEW, 24 EXTEND, 30 MAP, 6 RECONCILE; 44 P0). Its `related_candidate_requirements` column names rows of the current `OAIF2-0nn` register, or the explicit `UNMAPPED` sentinel where the current register carries no counterpart row (36 of 80). Those links were re-derived by topical correspondence on 2026-12-19; they are not recovered lineage from the pre-2.0.0 candidate register this record was originally written against, which the clean sheet removed, and they are preliminary trace leads rather than verified equivalence. `tests/test_research_coverage_register.py` checks that every named ID exists and that these counts hold. Prioritize a small semantic core; domain and binding profiles are independently selectable. Prefer existing standards where qualified, explicitly record unsupported semantics, and add original OAIF definitions only when a documented unmet need justifies them.

Evidence levels: the following 55 sources were surfaced from public searches and assessed at overview/extract level; no complete normative clause survey, proprietary API audit, source-code import, rights clearance or external conformance campaign was completed. Each stakeholder group includes both source-backed examples and **unverified individual research leads**. Listing a company is not evidence that it has an SDV platform or participates in OAIF. Do not infer affiliation, endorsement, capability, corporate status or current product support. Validate each lead against exact dated first-party artifacts, including local-language evidence, before use. Several regions lack sufficient evidence, especially Africa, Oceania, parts of South America, Southeast Asia and the Middle East; local specialists and OEM input are required. Regulatory applicability needs separate legal review.

## Stakeholder discovery register

| Region / segment | Organizations / research leads | Source references (group-level only) | Coverage focus / next step |
|---|---|---|---|
| Europe passenger OEMs | Volkswagen Group; Audi; Porsche; Škoda; SEAT/Cupra; BMW; MINI; Mercedes-Benz; smart; Renault; Dacia; Alpine; Stellantis; Fiat; Peugeot; Citroën; Opel; DS; Alfa Romeo; Maserati; Volvo Cars; Polestar; JLR; Aston Martin; Ferrari; McLaren; Lotus; Rimac | S01,S02,S08,S09 | Zonal/domain integration, luxury and mass-market variants, hybrid/EV, OTA and cockpit; per-company sources still required |
| North America passenger OEMs | Tesla; Ford; GM; Cadillac; Chevrolet; Buick; GMC; Rivian; Lucid; Scout Motors; Fisker legacy service context | S01 | Central compute, legacy migration, pickup variants, fleet, long-lived software; verify active/legacy status per entity |
| Japan OEMs | Toyota; Lexus; Daihatsu; Honda; Acura; Nissan; Infiniti; Mazda; Subaru; Suzuki; Mitsubishi Motors; Isuzu; Hino | S03,S04,S15,S16,S17 | Compact MCU to premium HPC; cross-domain services, regional APIs, lean and hybrid architectures |
| Korea OEMs | Hyundai; Kia; Genesis; KG Mobility; Renault Korea | S05 | Central/zonal, AI, OTA, export variants |
| China OEMs | BYD; Denza; Yangwang; Geely; Zeekr; Lynk & Co; SAIC; MG; IM Motors; Changan; Deepal; Avatr; Chery; Exeed; Jetour; Great Wall; Haval; Wey; Ora; GAC; Aion; BAIC; Arcfox; Dongfeng; Voyah; FAW; Hongqi; NIO; Onvo; Firefly; XPeng; Li Auto; Xiaomi; Leapmotor; Seres; JAC; JMC | S06,S07,S14 | Integrated and supplier-led stacks, domestic chip/OS options, cockpit/AI, regional data constraints |
| India and South Asia | Tata Motors; Mahindra; Maruti Suzuki; Ashok Leyland; Eicher/VE Commercial Vehicles; Bajaj Auto; TVS Motor; Hero MotoCorp; Ather Energy; Ola Electric; Force Motors; Bangladesh and Pakistan assembly ecosystems | S12,S13,S30,S32 | Low-cost hardware, two/three-wheel, commercial fleet, offline service and regional variation |
| Southeast Asia and Oceania | VinFast; THACO; Proton; Perodua; Naza; Thailand and Indonesia automotive assembly ecosystems; Australian specialty and mining vehicle integrators; New Zealand specialty mobility | S31 | Regional OEM-specific research outstanding; low-cost EV, connectivity, repair and localization |
| Middle East and Africa | Ceer; Lucid Saudi operations; W Motors; Togg; Iran Khodro; SAIPA; Morocco and Egypt assembly ecosystems; South African OEM plants and telematics suppliers; Kenya and Ghana mobility/assembly ecosystems | S22,S33 | Heat/dust, regional data, manufacturing, connectivity and affordable fleets; public company-specific evidence incomplete |
| Latin America | Stellantis Brazil; Volkswagen do Brasil; GM South America; Toyota Argentina/Brazil; Renault Brazil; Marcopolo; Agrale; Volare; regional flex-fuel, bus and mining integrators | S34 | Flex-fuel and regional powertrain mapping, production/service, fleet, intermittent connectivity; historical source not current SDV proof |
| Heavy-duty, off-highway and specialty OEMs | TRATON; Scania; MAN; International; Volkswagen Truck & Bus; Volvo Group; Mack; Renault Trucks; Daimler Truck; Freightliner; Fuso; Western Star; PACCAR; DAF; Kenworth; Peterbilt; Iveco; Ford Trucks; Sinotruk; Foton; Yutong; BYD Bus; Alexander Dennis; Solaris; New Flyer; Gillig; Caterpillar; Komatsu; Deere; CNH; AGCO; CLAAS; JCB; Kubota; Hitachi Construction Machinery; Liebherr | S10,S11,S51 | J1939, trailers, long uptime, duty cycles, ISOBUS and specialty equipment; individual evidence outstanding |
| Tier 1 systems and modules | Bosch; ETAS; AUMOVIO; Continental legacy systems; Aptiv; Wind River; ZF; Forvia; Hella; Valeo; Denso; Aisin; Hitachi Astemo; Marelli; Hyundai Mobis; HL Mando; LG Magna; Magna; Lear; Visteon; Panasonic Automotive; Harman; Yazaki; Sumitomo Electric; Leoni; TE Connectivity; Amphenol; BorgWarner; Schaeffler; Garrett Motion; Dana; GKN Automotive; Brembo; Knorr-Bremse; Wabco legacy; Autoliv; Joyson; Tokai Rika; Koito; Stanley Electric | S18,S19,S20,S21,S22,S23,S24 | Module integration, sensors, actuation, networks, safety, lifecycle; many individual sources outstanding |
| China and Asian suppliers | Huawei automotive; Desay SV; ThunderSoft; iSOFT; Neusoft Reach; Banma; Horizon Robotics; Black Sesame Technologies; RoboSense; Hesai; Sunny Optical; CATL; CALB; EVE Energy; Gotion; Momenta; Pony.ai; WeRide; DJI Automotive; FPT; Foxconn/MIH; MediaTek; Samsung; LG Electronics | S14,S31 | Supplier-led software, battery, sensors, computing, regional OS and integration; individual sources outstanding |
| Silicon, computing and connectivity | NXP; Infineon; Renesas; Qualcomm; NVIDIA; Texas Instruments; STMicroelectronics; AMD; Intel; Mobileye; Arm; SiFive; RISC-V ecosystem; Microchip; Analog Devices; onsemi; Broadcom; Marvell; Realtek; Nordic Semiconductor; u-blox; Sony Semiconductor; Samsung Semiconductor; SK hynix; Micron; Kioxia; TSMC; GlobalFoundries; Bosch semiconductor | S25,S26,S27,S28,S29 | MCU, HPC, CPU/GPU/NPU, sensor I/O, memory, network, isolation; exact products and support matrices require separate verification |
| Operating systems, middleware and open platforms | AUTOSAR; Eclipse S-CORE; Eclipse KUKSA; Eclipse uProtocol; Eclipse Velocitas; Eclipse OpenSOVD; SOAFEE; Android Automotive; AGL; Linux; Zephyr; FreeRTOS; QNX; Wind River VxWorks; Green Hills INTEGRITY; Elektrobit; Vector MICROSAR; ETAS RTA; TTTech Auto; Red Hat; Ubuntu; SEL4 ecosystem; ROS 2; DDS vendors RTI/Eprosima/Cyclone DDS; Zenoh; OpenSynergy | S35,S36,S37,S38,S39,S40,S43,S46,S47 | Portability and bindings; no dependency mandated; exact releases and license checks outstanding |
| Engineering, test, cloud and infrastructure vendors | Vector; dSPACE; ETAS; Lauterbach; MathWorks; Siemens; Synopsys; Cadence; Ansys; Applied Intuition; IPG Automotive; AVL; IAV; FEV; HORIBA; Keysight; NI/Emerson; Rohde & Schwarz; PTC; IBM; Dassault Systèmes; Modelon; BTC Embedded Systems; Amazon AWS; Microsoft Azure; Google Cloud; Tata Elxsi; KPIT; Tata Technologies; LTTS; HCLTech; Infosys; Wipro; TCS; Tech Mahindra; Capgemini; Accenture; Cognizant; Luxoft/DXC; FPT; EPAM; GlobalLogic; Tietoevry; Bertrandt; EDAG; Akkodis | S09,S12,S29,S30,S31,S32,S33,S44 | Tool interoperability, virtual ECU, test automation, trace, CI, manufacturing, cloud portability; individual sources outstanding |
| Standards and industry institutions | ISO; IEC; SAE; UNECE WP.29; AUTOSAR; ASAM; COVESA; Eclipse Foundation; SOAFEE; JASPAR; JAMA; JSAE; OSDVI; IEEE; IETF; OMG; The Open Group; Open Alliance; ETSI; 3GPP; CAN in Automation; LIN Consortium legacy; OPEN Alliance; CharIN; Open Charge Alliance; OASIS; OPC Foundation; Modelica Association; Khronos; W3C; W3C automotive legacy; Catena-X; Automotive Grade Linux; Linux Foundation; RISC-V International; AVNU Alliance; MOST legacy; FlexRay legacy; AEC; AIAG; VDA; ZVEI; CLEPA; ACEA; OICA; NHTSA; China CAICV/CATARC/SAC; India ARAI/ICAT/BIS; Japan MLIT; Korea KATRI; regional regulators | S02,S15,S16,S17,S35,S36,S38,S41,S42,S44,S45,S48,S49,S50,S51,S52,S53,S54 | Exact editions, public access, rights, scope and regional applicability must be verified; memberships and certification not claimed |

## Public source index

| ID | Publisher / topic | URL | Evidence type | OAIF implication |
|---|---|---|---|---|
| S01 | IEA global vehicle software report | https://www.iea.org/reports/vehicle-software-and-software-defined-vehicles | Secondary synthesis | Global OEM architecture, supply-chain and operating model |
| S02 | European Commission digital vehicle ecosystem | https://digital-strategy.ec.europa.eu/en/policies/digital-vehicle-ecosystem | Government | Open components, portability, competitiveness |
| S03 | Toyota/Woven Arene | https://woven.toyota/en/technology/arene | OEM | SDK, tools, data lifecycle |
| S04 | Honda ASIMO OS | https://global.honda/en/tech/Honda_SDV_ASIMO_OS/ | OEM | Cross-domain control, architecture and applications |
| S05 | Hyundai Pleos technology | https://pleos.ai/technology/?locale=en-US | OEM | Central compute, distributed control, OTA, AI |
| S06 | NIO full stack | https://www.nio.com/innovation | OEM | Full-domain OS, sensor and vehicle service integration |
| S07 | XPeng AI engineering | https://www.xpeng.com/ai-engineering | OEM | Modular vehicle solutions, AI and compute, CEA |
| S08 | Renault SDV overview | https://www.renaultgroup.com/en/magazine/technology/sdv-how-software-is-transforming-the-automobile/ | OEM | Central computing, Android, digital twin and cloud |
| S09 | Stellantis dSPACE collaboration | https://www.stellantis.com/en/news/press-releases/2025/january/stellantis-partners-with-dspace-to-accelerate-cloud-based-development-of-vehicles | OEM | SIL/HIL, continuous validation, software platforms |
| S10 | TRATON ONE OS | https://traton.com/en/newsroom/press-releases/the-traton-group-and-applied-intuition-announce-traton-one-os.html | OEM | Shared commercial vehicle platform |
| S11 | Volvo Group / Daimler Truck Coretura | https://www.volvogroup.com/en/news-and-media/news/2025/jun/volvo-group-and-daimler-truck-launch-coretura---a-joint-venture-to-unlock-the-digital-future-of-commercial-vehicles.html?trk=article-ssr-frontend-pulse_little-text-block | OEM | Heavy-duty platform collaboration |
| S12 | Mahindra / Vector collaboration | https://www.vector.com/en/company/press/press-releases/strategic-collaboration-between-mahindra-and-vector-informatik/ | Supplier | Indian EV network architecture |
| S13 | Tata Motors t.idal reporting | https://www.business-standard.com/companies/news/tata-motors-accelerates-shift-to-software-defined-vehicles-126061600434_1.html | Secondary | Indian hardware/software separation |
| S14 | Rhodium China software stack | https://rhg.com/research/connected-devices-and-chinas-position-in-the-software-stack/ | Secondary | Chinese centralized and technology-led architectures |
| S15 | Japan Mobility DX API standardization | https://www.mobilitydx.go.jp/en/journal/009/ | Government initiative | JASPAR, OSDVI and industry collaboration |
| S16 | JASPAR working groups | https://www.jaspar.jp/english/activitiesWorkingGroups | Industry association | In-vehicle software, connectivity and TSN |
| S17 | COVESA/JASPAR collaboration | https://covesa.global/covesa-and-jaspar-collaborate-to-accelerate-sdv-api-standardization/ | Industry association | International vehicle API coordination |
| S18 | Bosch SDV portfolio | https://www.bosch-mobility.com/en/mobility-topics/sdv-portfolio/ | Tier 1 | Vehicle-as-code, portability and end-to-end engineering |
| S19 | Aptiv LINC platform | https://www.aptiv.com/en/solutions/linc | Tier 1 | Orchestration and lifecycle |
| S20 | Aptiv software and services | https://www.aptiv.com/en/solutions/software-and-services | Tier 1 | Scheduling, security, OTA and DevOps |
| S21 | AUMOVIO software | https://engineering-solutions.aumovio.com/end-to-end-solutions/software-products/ | Tier 1 | Integration on third-party hardware |
| S22 | Valeo SDV | https://www.valeo.com/en/everything-you-need-to-know-about-the-software-defined-vehicle-sdv/ | Tier 1 | Central ECUs and global development |
| S23 | Hyundai Mobis / Wind River | https://www.windriver.com/news/press/news-20250916 | Tier 1/platform | Engineering lifecycle automation |
| S24 | Denso SOAFEE blueprint | https://www.soafee.io/blog/2025/denso-develops-deterministic-middleware-for-sdv/ | Tier 1/initiative | Deterministic middleware, mixed workloads |
| S25 | Renesas RoX | https://www.renesas.com/en/products/automotive-products/automotive-system-chips-socs/r-car-family-software-tools?prerender=1 | Silicon | Reference platforms, multiple OS options |
| S26 | Qualcomm Snapdragon Ride | https://www.qualcomm.com/automotive/solutions/snapdragon-ride | Silicon | ADAS compute and car-to-cloud |
| S27 | NVIDIA DRIVE AGX | https://developer.nvidia.com/drive/agx/ | Silicon | GPU, ISP, accelerator and sensor I/O |
| S28 | Infineon/Qualcomm central compute | https://www.infineon.com/press-release/2026/infpr202611-023 | Silicon | Safety management, memory and connectivity |
| S29 | Lauterbach SDV | https://www.lauterbach.com/sdv | Tool vendor | Multi-architecture debugging and tracing |
| S30 | Tata Elxsi SDV | https://www.tataelxsi.com/news-and-events/news/software-defined-vehicles-a-perspective-from-tata-elxsi | Engineering supplier | Vehicle variants and validation |
| S31 | FPT SOAFEE | https://www.soafee.io/news/2024/fpt-announcement/ | Engineering supplier | Vietnamese virtual ECU and engineering ecosystem |
| S32 | Tech Mahindra SOAFEE | https://www.soafee.io/news/2025/tech-mahindra-announcement/ | Engineering supplier | Cloud-native automotive architecture |
| S33 | Ceer / Siemens | https://news.siemens.com/en-us/ceer-siemens-xcelerator/ | OEM/tool vendor | Saudi EV design, validation and manufacturing |
| S34 | Stellantis Brazil R&D | https://www.media.stellantis.com/br-en/corporate/press/fiat-chrysler-automobiles-expands-investment-in-automotive-intelligence-in-brazil-and-inaugurates-research-and-development-center-in-pernambuco | OEM historical | Brazil software engineering lead, not current SDV architecture proof |
| S35 | AUTOSAR Classic | https://www.autosar.org/standards/classic-platform | Standards overview | MCU application/RTE/BSW mapping |
| S36 | AUTOSAR Adaptive | https://www.autosar.org/standards/adaptive-platform/ | Standards overview | Functional clusters, signal-to-service mapping |
| S37 | AUTOSAR CAPI | https://www.autosar.org/capi | Standards initiative | Common adaptive implementation research lead |
| S38 | Eclipse SDV projects | https://projects.eclipse.org/working-group/eclipse-software-defined-vehicle?page=0 | Open-source initiative | Project inventory and potential interoperability |
| S39 | Eclipse S-CORE | https://eclipse.dev/score/ | Open-source initiative | HPC core stack; pin exact components before mapping |
| S40 | Eclipse KUKSA | https://projects.eclipse.org/projects/automotive.kuksa | Open-source initiative | Vehicle data orchestration |
| S41 | COVESA VSS | https://covesa.global/project/vehicle-signal-specification/ | Standards overview | Vehicle data vocabulary |
| S42 | COVESA VISS | https://covesa.global/project/vehicle-information-service-specification/ | Standards overview | Vehicle data API |
| S43 | Eclipse SDV compendium | https://outreach.eclipse.foundation/eclipse-sdv-compendium-landing | Initiative overview | uProtocol, S-CORE, KUKSA and other project leads |
| S44 | ASAM standards catalog | https://www.asam.net/standards/ | Standards overview | Diagnostics, simulation, testing, calibration, measurement |
| S45 | ASAM SOVD | https://www.asam.net/standards/detail/sovd/ | Standards overview | Service-oriented diagnostics |
| S46 | Eclipse OpenSOVD | https://projects.eclipse.org/projects/automotive.opensovd | Open-source initiative | SOVD implementation |
| S47 | Android Automotive VHAL | https://source.android.com/docs/automotive/vhal | Open-source documentation | Vehicle property abstraction |
| S48 | ISO 26262 series overview | https://www.iso.org/publication/PUB200262.html | Standards overview | Functional safety lifecycle |
| S49 | ISO 21448 overview | https://www.iso.org/standard/77490.html | Standards overview | Safety of intended functionality |
| S50 | ISO/SAE 21434 overview | https://www.iso.org/standard/70918.html | Standards overview | Cybersecurity engineering |
| S51 | SAE J1939 application layer | https://saemobilus.sae.org/standards/j193971_202502-vehicle-application-layer | Standards overview | Commercial and off-road vehicles |
| S52 | SAE J2534 overview | https://saemobilus.sae.org/standards/j2534_201907-recommended-practice-pass-thru-vehicle-programming | Standards overview | Pass-through programming mapping lead |
| S53 | ETSI ITS | https://www.etsi.org/technical-groups/its/ | Standards overview | Cooperative ITS and V2X |
| S54 | Open Charge Alliance OCPP | https://openchargealliance.org/protocols/open-charge-point-protocol/ | Standards overview | Charger-to-management-system interface |
| S55 | Eclipse S-CORE 1.0 mailing list | https://www.eclipse.org/lists/sdv-wg/msg00938.html | Project communication | Release and verification-program lead; not certification evidence |

## Standards mapping backlog (not verified mappings)

- Semantic and platform: AUTOSAR Classic, Adaptive, Foundation, application interfaces and CAPI; POSIX; Eclipse S-CORE; VSS/VISS, KUKSA, uProtocol, AAOS VHAL; OMG IDL/DDS; FMI/SSP; JSON Schema, CBOR, protobuf, CDR.
- Vehicle networks: ISO 11898 CAN/CAN FD/CAN XL, LIN, Ethernet/OPEN Alliance, IEEE 802.1 TSN and 802.1AS, IEEE 1588 PTP, FlexRay, J1939, ISO 15765, ISO 13400, SOME/IP, ISOBUS ISO 11783. Treat these as leads, not exact edition claims.
- Diagnostics and engineering: ASAM SOVD, ODX, OTX, XCP/A2L, MDF, ODS, XIL; ISO 14229 UDS, ISO 15031, SAE J1979/J2534; OMG ReqIF and SysML v2; AUTOSAR ARXML; ASAM OSI, OpenDRIVE, OpenSCENARIO, OpenLABEL, OpenODD, OpenCRG; FMI/SSP.
- Energy and mobility: ISO 15118, IEC 61851, OCPP (charger/backend), IEC 63110, ETSI ITS, 3GPP V2X, SAE J2735, regional V2X and emergency-call rules; battery and manufacturing data standards including OPC UA.
- Assurance and lifecycle: ISO 26262, ISO 21448, ISO/SAE 21434, ISO 24089, UNECE R155/R156 and applicable national equivalents, ISO PAS 8800, Automotive SPICE, SPDX, CycloneDX, SLSA, Uptane/TUF, applicable privacy and data regulation. No compliance or safety certification follows from mapping.

## Engineering execution and release gates

1. Reconcile existing gap register G01–G11 against current code and tests, maintaining separate strict and loss-tolerant profiles.
2. Review every proposed coverage row with a concrete producer/consumer use case; disposition as existing, refinement, external mapping, genuinely new, or explicit exclusion. Avoid duplication with current 90 candidates. Establish trace from need to requirement, contract, binding, test and evidence.
3. For each external standard: identify exact version, access/license, semantic scope, unsupported behavior, rights, public evidence, and testable mapping. Do not reproduce restricted material.
4. Sample at least distributed legacy ECUs, domain controllers, central/zonal computers, low-cost two/three-wheel EVs, heavy-duty trucks and buses, off-highway, simulated vehicles, and fleet/cloud; include proprietary and open runtime models.
5. Freeze small core only after independent technical review and rights checks. Establish independent implementations, bounded resource evidence and cross-repository exact-revision testing. Keep unqualified domains as optional planned profiles and do not claim automotive production readiness.
6. Establish geographic discovery coverage with country/market, stakeholder role, source date, exact architecture or interface evidence, applicability, reviewer and next action. Extend the register until relevant publicly accessible stakeholders have an evidence-backed disposition; unavailable proprietary evidence must be explicitly recorded.
7. Link to OAIF #24, #25, #56–#60 and ZARC #1231 through normal reviewed planning; this increment does not close issues or change consumer pins.

## Definition of done for this increment

A reviewable coverage inventory and public discovery leads exist. Open work: independent review, source-by-source exact-version verification, necessity decisions, requirement refinement, mappings and conformance. No baseline approval or release act.
