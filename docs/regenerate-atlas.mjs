// Run from a temporary directory as described in docs/atlas.md.
import { readFileSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { geoNaturalEarth1, geoPath, geoGraticule } from 'd3-geo'
import { feature } from 'topojson-client'

const pkg = createRequire(import.meta.url)
const names = {
  'Central African Rep.': 'Central African Republic', 'Eq. Guinea': 'Equatorial Guinea',
  'Dem. Rep. Congo': 'Democratic Republic of the Congo', Congo: 'Republic of the Congo',
  'S. Sudan': 'South Sudan', "Côte d'Ivoire": 'Côte d’Ivoire', eSwatini: 'Eswatini',
  'United States of America': 'United States', 'Dominican Rep.': 'Dominican Republic',
  'Bosnia and Herz.': 'Bosnia and Herzegovina', Macedonia: 'North Macedonia',
  'Solomon Is.': 'Solomon Islands', 'Antigua and Barb.': 'Antigua and Barbuda',
  'Marshall Is.': 'Marshall Islands', 'São Tomé and Principe': 'São Tomé and Príncipe',
  'St. Kitts and Nevis': 'Saint Kitts and Nevis', 'St. Vin. and Gren.': 'Saint Vincent and the Grenadines',
  'Cabo Verde': 'Cape Verde', Vatican: 'Vatican City',
}


// Regions are browsing shortcuts. Historical topics remain searchable independently.
const regions = {
  'Africa': [
    'Algeria', 'Angola', 'Benin', 'Botswana', 'Burkina Faso', 'Burundi',
    'Cameroon', 'Cape Verde', 'Central African Republic', 'Chad', 'Comoros', 'Congo',
    'Côte d’Ivoire', 'Democratic Republic of the Congo', 'Djibouti', 'Egypt', 'Equatorial Guinea', 'Eritrea',
    'Eswatini', 'Ethiopia', 'Gabon', 'Gambia', 'Ghana', 'Guinea',
    'Guinea-Bissau', 'Kenya', 'Lesotho', 'Liberia', 'Libya', 'Madagascar',
    'Malawi', 'Mali', 'Mauritania', 'Mauritius', 'Morocco', 'Mozambique',
    'Namibia', 'Niger', 'Nigeria', 'Republic of the Congo', 'Rwanda', 'São Tomé and Príncipe',
    'Senegal', 'Seychelles', 'Sierra Leone', 'Somalia', 'South Africa', 'South Sudan',
    'Sudan', 'Tanzania', 'Togo', 'Tunisia', 'Uganda', 'Zambia',
    'Zimbabwe',
  ],
  'Asia': [
    'Afghanistan', 'Armenia', 'Azerbaijan', 'Bahrain', 'Bangladesh', 'Bhutan',
    'Brunei', 'Cambodia', 'China', 'Cyprus', 'Georgia', 'Hong Kong',
    'India', 'Indonesia', 'Iran', 'Iraq', 'Israel', 'Japan',
    'Jordan', 'Kazakhstan', 'Korea', 'Kuwait', 'Kyrgyzstan', 'Laos',
    'Lebanon', 'Malaysia', 'Maldives', 'Mongolia', 'Myanmar', 'Nepal',
    'North Korea', 'Oman', 'Pakistan', 'Palestine', 'Persia', 'Philippines',
    'Qatar', 'Saudi Arabia', 'Singapore', 'South Korea', 'Sri Lanka', 'Syria',
    'Taiwan', 'Tajikistan', 'Thailand', 'Timor-Leste', 'Turkey', 'Turkmenistan',
    'United Arab Emirates', 'Uzbekistan', 'Vietnam', 'Yemen',
  ],
  'Europe': [
    'Albania', 'Andorra', 'Austria', 'Belarus', 'Belgium', 'Bosnia and Herzegovina',
    'Bulgaria', 'Croatia', 'Czechia', 'Denmark', 'East Germany', 'England',
    'Estonia', 'Finland', 'France', 'Germany', 'Greece', 'Hungary',
    'Iceland', 'Ireland', 'Italy', 'Kosovo', 'Latvia', 'Liechtenstein',
    'Lithuania', 'Luxembourg', 'Malta', 'Moldova', 'Monaco', 'Montenegro',
    'Netherlands', 'North Macedonia', 'Northern Ireland', 'Norway', 'Poland', 'Portugal',
    'Romania', 'Russia', 'San Marino', 'Scotland', 'Serbia', 'Slovakia',
    'Slovenia', 'Soviet Union', 'Spain', 'Sweden', 'Switzerland', 'Ukraine',
    'United Kingdom', 'Vatican City', 'Wales', 'West Germany', 'Yugoslavia',
  ],
  'North America': [
    'Antigua and Barbuda', 'Bahamas', 'Barbados', 'Belize', 'Canada', 'Costa Rica',
    'Cuba', 'Dominica', 'Dominican Republic', 'El Salvador', 'Grenada', 'Guatemala',
    'Haiti', 'Honduras', 'Jamaica', 'Mexico', 'Nicaragua', 'Panama',
    'Puerto Rico', 'Saint Kitts and Nevis', 'Saint Lucia', 'Saint Vincent and the Grenadines', 'Trinidad and Tobago', 'United States',
  ],
  'Oceania': [
    'Australia', 'Fiji', 'Kiribati', 'Marshall Islands', 'Micronesia', 'Nauru',
    'New Zealand', 'Palau', 'Papua New Guinea', 'Samoa', 'Solomon Islands', 'Tonga',
    'Tuvalu', 'Vanuatu',
  ],
  'South America': [
    'Argentina', 'Bolivia', 'Brazil', 'Chile', 'Colombia', 'Ecuador',
    'Guyana', 'Paraguay', 'Peru', 'Suriname', 'Uruguay', 'Venezuela',
  ],
}

function countries(scale) {
  const topology = pkg('world-atlas/countries-' + scale + 'm.json')
  const data = feature(topology, topology.objects.countries)
  data.features = data.features.filter(f => f.properties.name !== 'Antarctica')
  return data
}

const catalog = JSON.parse(readFileSync(process.argv[2], 'utf8'))
const world = countries(110)
const projection = geoNaturalEarth1().fitWidth(1100, world)
const draw = geoPath(projection).digits(1)
const graticule = draw(geoGraticule().step([30, 30]).precision(10)())
const borders = {}, dots = {}
const title = f => names[f.properties.name] || f.properties.name
for (const f of world.features) borders[title(f)] = draw(f)

// Represent the smaller places missing at 1:110m with a point in the largest polygon.
for (const f of countries(50).features) {
  const name = title(f)
  if (borders[name] || !Object.hasOwn(catalog, name)) continue
  const geometry = f.geometry.type === 'Polygon' ? f.geometry :
    f.geometry.coordinates.map(coordinates => ({ type: 'Polygon', coordinates }))
      .sort((a, b) => draw.area(b) - draw.area(a))[0]
  dots[name] = draw.centroid(geometry).map(n => +n.toFixed(1))
}
// Tuvalu has no geometry in either source. Place its marker at Funafuti.
dots.Tuvalu = projection([179.19, -8.52]).map(n => +n.toFixed(1))
const known = Object.values(regions).flat()
const missing = Object.keys(catalog).filter(place => !known.includes(place))
if (missing.length) throw Error('Assign new places to regions: ' + missing.join(', '))
writeFileSync(process.argv[3], JSON.stringify({ regions, graticule, borders, dots }, null, 2) + '\n')
