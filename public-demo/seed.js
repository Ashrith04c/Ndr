
const demoRows = [
    ['984512039', 'Ananya Sharma', 'Mamaearth', 1249, 'Mumbai', '400053', 'hi', 'address_update', 2, 'Landmark added & TMS synced'],
    ['984511884', 'Vikramaditya Nair', 'boAt Lifestyle', 2199, 'Bengaluru', '560038', 'en', 'pending', 11, 'Awaiting slot confirmation'],
    ['984511702', 'Raghavendra Rao', 'Snitch', 1890, 'Hyderabad', '500081', 'te', 'rto', 24, 'Return confirmed by customer'],
    ['984511519', 'Karthik Subramanian', 'Lenskart', 3400, 'Chennai', '600040', 'ta', 'contacted', 38, 'Payment option shared'],
    ['984511410', 'Priya Chatterjee', 'Nykaa', 1650, 'Mumbai', '400053', 'bn', 'reattempt', 51, 'Rescheduled to morning'],
    ['984511298', 'Siddharth Deshmukh', 'Bombay Shaving Co.', 899, 'Pune', '411021', 'mr', 'address_update', 60, 'Flat #402 & pin verified']
]
const cities = ['Mumbai', 'Bengaluru', 'Hyderabad', 'Chennai', 'Delhi', 'Pune', 'Patna', 'Lucknow']
const couriers = ['Delhivery Surface', 'BlueDart Express', 'Xpressbees Air', 'Shadowfax', 'Delhivery Air', 'Ecom Express']
const reasonsDemo = ['ADDRESS_ISSUE', 'FUTURE_DELIVERY_REQUESTED', 'CUSTOMER_NOT_REACHABLE', 'COD_NOT_READY', 'FUTURE_DELIVERY_REQUESTED', 'ADDRESS_ISSUE']
function generateDemo(i, now) {
    const n = ((i - 6) * 733) % 1994
    const [num, name, brand, amount, city, pin, lang, kind, age, caption] = demoRows[i] || [String(984511297 - i), 'Demo Customer ' + (i + 1), demoRows[i % 6][2], 399 + (i * 461) % 3200, cities[i % 8], ['400053', '560038', '500081', '600040', '110016', '411021', '800001', '226010'][i % 8], ['en', 'hi', 'ta', 'hinglish'][i % 4], n < 681 ? 'reattempt' : n < 1098 ? 'pending' : n < 1677 ? 'contacted' : 'rto', 65 + i * 4]
    const updated = now - age * 60000, started = updated - 18 * 60000, awb = 'DLV' + num
    const status = kind === 'rto' ? 'Returned' : kind === 'pending' ? (n >= 681 && n <= 683 ? 'Needs agent' : i === 1 ? 'Waiting' : 'Queued') : kind === 'contacted' ? 'Waiting' : 'Rescued'
    const outcome = ['Rescued', 'Returned'].includes(status) ? kind : undefined
    const slot = slots(now)[1]
    const messages = []
    if (status !== 'Queued') messages.push({ from: 'Relay', text: `Hi ${name.split(' ')[0]}, our ${couriers[i % 6]} rider attempted to deliver your ${brand} COD order (₹${amount.toLocaleString('en-IN')} · AWB ${awb}) today, but no one was available. Would you like to reschedule delivery or switch to prepaid UPI?`, time: started })
    if (i === 1) messages.push({ from: 'Customer', text: 'Sorry, I was in a meeting. Please deliver tomorrow afternoon between 2:00 PM and 5:00 PM.', time: updated }, { from: 'Relay', text: `Got it! Confirming re-attempt for ${slot}, afternoon at Indiranagar 100ft Rd, Bengaluru. Please reply “Confirm” to lock this slot.`, time: updated })
    if (outcome) messages.push({ from: 'Customer', text: kind === 'rto' ? 'Please return this order.' : kind === 'reattempt' ? 'Please deliver in the morning.' : 'Please update the landmark.', time: updated - 120000 }, { from: 'Relay', text: 'Please confirm this request.', time: updated - 60000 }, { from: 'Customer', text: 'Yes, confirmed.', time: updated }, { from: 'Relay', text: caption || 'Request recorded.', time: updated })
    if (status === 'Needs agent') messages.push({ from: 'Customer', text: 'Can I speak to an agent?', time: updated })
    return { awb, ndr_id: 'DEMO' + i, customer: { name }, lang, brand, amount, city, pin, carrier: couriers[i % 6], reason: reasonsDemo[i % 6], status, started, updated, messages, outcome, caption, attempt: 1 + i % 3, phone: '••••• ' + String(10000 + (i * 1357 + 1290) % 90000), address: { city, pincode: pin }, pending: i === 1 ? { action: 'reattempt', body: { date: slot, slot: 'afternoon' } } : undefined }
}
function view(c) {
    const { messages, customer, address, ...item } = c
    return { ...item, id: c.awb, name: customer.name, mode: 'COD', time: c.started, count: messages.filter(m => m.from !== 'Customer').length, preview: messages.at(-1)?.text || 'Awaiting outreach', eligible: c.status === 'Queued' || (c.status === 'Waiting' && !c.reminded && messages.length === 1 && Date.now() - c.started >= 1800000), pending: c.pending?.action }
}

