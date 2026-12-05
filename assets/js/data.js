/* Las Rosas: site data. Edit here, every page reads it.
 *
 * HOURS: from an older Time Out listing (Wed–Sat, 6 PM–3 AM). Confirm with the bar before launch.
 * EVENTS: entries marked sample:true are placeholders for this concept (format, not real bookings).
 *         They have no fixed date: dow (0 = Sun … 6 = Sat) and week (0 = this week, 1 = next…) put them on
 *         the calendar from today, so the concept never shows an empty lineup. Swap in real dates ("date").
 *         Entries with sample:false are real past nights, from press and event listings.
 */
window.LR = {
  address: "2898 NW 7th Ave, Miami, FL 33127",
  neighborhood: "Allapattah, Miami",
  instagram: "lasrosasmiami",
  booking: "nayra@lasrosasmiami.com",

  // The band form on play.html. Leave endpoint empty and the form opens the visitor's email app,
  // addressed to email, with everything filled in. Paste a form service URL (Formspree, Basin,
  // a Google Apps Script web app…) into endpoint and submissions post straight there instead.
  submissions: { endpoint: "", email: "nayra@lasrosasmiami.com" },
  maps: "https://www.google.com/maps/search/?api=1&query=Las+Rosas+2898+NW+7th+Ave+Miami+FL+33127",
  timezone: "America/New_York",

  // 0 = Sunday … 6 = Saturday. [open, close] in hours; a close past 24 means after midnight (27 = 3 AM).
  hours: {
    0: null,
    1: null,
    2: null,
    3: [18, 27],
    4: [18, 27],
    5: [18, 27],
    6: [18, 27]
  },

  events: [
    // ---------- upcoming (sample lineup for the concept)
    { sample: true, dow: 5, week: 0, kind: "live", title: "Friday Triple Bill", lineup: ["Punk", "Garage", "Indie"], blurb: "Three local bands on the back stage under the neon rose.", doors: "9 PM", price: "Free before 10" },
    { sample: true, dow: 6, week: 0, kind: "dj", title: "Back Room Disco", lineup: ["Italo-disco", "Synth", "Cosmic"], blurb: "Mirror ball on, lights low, records till close.", doors: "10 PM", price: "$10" },
    { sample: true, dow: 3, week: 1, kind: "bar", title: "Jukebox Wednesday", lineup: ["Pool", "Jukebox", "Patio"], blurb: "No band, no cover. Feed the jukebox, rack the table.", doors: "6 PM", price: "Free" },
    { sample: true, dow: 4, week: 1, kind: "live", title: "New Blood", lineup: ["First shows", "Open bill"], blurb: "Bands playing their first or second show ever. Be nice. Be loud.", doors: "8 PM", price: "$5" },
    { sample: true, dow: 5, week: 1, kind: "dj", title: "Darkwave Night", lineup: ["Darkwave", "Post-punk", "Coldwave"], blurb: "Black clothes, red light, fog machine.", doors: "10 PM", price: "Free before 11" },
    { sample: true, dow: 6, week: 1, kind: "live", title: "Garage Rock Showcase", lineup: ["Garage", "Surf", "Rock 'n' roll"], blurb: "Four bands, short sets, no breaks.", doors: "9 PM", price: "$10" },
    { sample: true, dow: 5, week: 2, kind: "live", title: "Basement Hardcore", lineup: ["Hardcore", "Punk"], blurb: "Fast, loud, short sets. Stage dives at your own risk.", doors: "9 PM", price: "$12" },
    { sample: true, dow: 6, week: 2, kind: "dj", title: "Patio Sessions", lineup: ["House", "Edits", "Latin"], blurb: "DJs on the back patio until the lights come on.", doors: "8 PM", price: "Free" },
    { sample: true, dow: 4, week: 3, kind: "special", title: "Thursday Takeover", lineup: ["Live bands", "DJs till close"], blurb: "A promoter takes the whole room: bands inside, DJs on the patio.", doors: "8 PM", price: "$20 adv" },
    { sample: true, dow: 5, week: 3, kind: "live", title: "Friday Triple Bill", lineup: ["Punk", "Garage", "Indie"], blurb: "Three more bands. Same stage, same rose.", doors: "9 PM", price: "Free before 10" },
    { sample: true, dow: 6, week: 3, kind: "dj", title: "Goth Night", lineup: ["Goth", "Deathrock", "Industrial"], blurb: "Bring your saddest boots.", doors: "10 PM", price: "$10" },

    // ---------- real past nights (Miami New Times, Miami & Beaches listings)
    { sample: false, date: "2026-11-06", kind: "special", title: "Roseblood Deathmatch III", lineup: ["PowerPlay", "Dracruel", "Vertical Burial", "To The Hilt", "Host: Otto Von Schirach"], blurb: "Idle Hands Productions: hardcore bands and wrestling without a ring.", doors: "", price: "From $22" },
    { sample: false, date: "2026-10-31", kind: "special", title: "Halloween: Night of Covers", lineup: ["Cover sets", "Costumes"], blurb: "Local bands in costume, playing someone else's songs.", doors: "9 PM", price: "" },
    { sample: false, date: "2026-08-29", kind: "dj", title: "Black Celebration", lineup: ["Lauren Palma", "Alexx in Chainss", "Castigo", "Laboratory (live)"], blurb: "Violetas takes over: darkwave, post-punk and a Depeche Mode set.", doors: "", price: "Free before 10" },
    { sample: false, date: "2026-08-07", kind: "special", title: "1 Year Anniversary", lineup: ["Live bands", "DJs", "Analog visuals", "Patio sets"], blurb: "Two nights for the first year back. Aug 7–8.", doors: "", price: "Free" },
    { sample: false, date: "2025-08-08", kind: "live", title: "The Reopening", lineup: ["Ladyboy", "Creature Cage", "The Jump Cuts"], blurb: "Three years dark, then the doors opened at 5 PM.", doors: "5 PM", price: "Free" }
  ]
};
