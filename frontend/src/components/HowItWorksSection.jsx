import { Link } from 'react-router-dom'
import { ClipboardList, Search, Scale, CalendarCheck, CheckCircle2, ArrowRight } from 'lucide-react'

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Tell us about your farm',
    desc: 'Share your crop, land size, farming work, and daily budget.',
    icon: ClipboardList,
  },
  {
    step: '02',
    title: 'Discover suitable equipment',
    desc: 'Get AI-matched machinery or browse verified listings near you.',
    icon: Search,
  },
  {
    step: '03',
    title: 'Compare rental options',
    desc: 'Compare up to 3 machines side-by-side on HP, capacity, and price.',
    icon: Scale,
  },
  {
    step: '04',
    title: 'Check availability',
    desc: 'View live calendar dates and calculate your exact rental cost.',
    icon: CalendarCheck,
  },
  {
    step: '05',
    title: 'Book your equipment',
    desc: 'Submit your booking request and track owner approval online.',
    icon: CheckCircle2,
  },
]

export default function HowItWorksSection() {
  return (
    <section className="border-b border-[#DDE7D5] bg-[#F5F3E9] py-16">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-[30px] font-extrabold text-[#102C24] sm:text-[36px]">
              How AgriRent AI Works
            </h2>
            <p className="mt-1.5 text-[16px] text-[#737D75]">
              Five simple steps from farm requirement to confirmed machinery booking.
            </p>
          </div>
          <Link to="/recommend" className="btn-lime px-5 text-sm">
            Start Smart Finder <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {WORKFLOW_STEPS.map((item) => {
            const Icon = item.icon
            return (
              <div
                key={item.step}
                className="agri-card flex flex-col justify-between rounded-2xl p-5 transition hover:border-[#174B38]"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#102C24] text-[#B7E36A]">
                      <Icon className="h-5 w-5" />
                    </span>
                    <span className="text-xs font-extrabold tracking-widest text-[#174B38]">
                      STEP {item.step}
                    </span>
                  </div>
                  <h3 className="mt-4 text-[17px] font-bold text-[#102C24]">
                    {item.title}
                  </h3>
                  <p className="mt-1.5 text-[14px] leading-relaxed text-[#647067]">
                    {item.desc}
                  </p>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}
