import Link from "next/link";
import { Logo } from "./Logo";

export function Footer() {
  return (
    <footer className="border-t border-[#E9E7DD] bg-white/80">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
          <div className="md:col-span-2 space-y-3">
            <Logo href="/" />
            <p className="max-w-sm text-sm text-[#747B8B] leading-relaxed">
              Personalized AI learning that adapts to real assessment evidence, surfaces
              verified educational resources, and explains every concept clearly.
            </p>
          </div>
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-[#15213D] mb-3">
              Platform
            </h4>
            <ul className="space-y-2 text-sm text-[#747B8B]">
              <li><Link href="/register" className="hover:text-[#0047FF]">Get Started</Link></li>
              <li><Link href="/#features" className="hover:text-[#0047FF]">Features</Link></li>
              <li><Link href="/#how-it-works" className="hover:text-[#0047FF]">How It Works</Link></li>
              <li><Link href="/login" className="hover:text-[#0047FF]">Sign In</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-[#15213D] mb-3">
              Principles
            </h4>
            <ul className="space-y-2 text-sm text-[#747B8B]">
              <li>Evidence-backed mastery</li>
              <li>Private student uploads</li>
              <li>Verified source links</li>
              <li>Accessible &amp; responsive</li>
            </ul>
          </div>
        </div>
        <div className="mt-10 flex flex-col sm:flex-row items-center justify-between gap-2 border-t border-[#E9E7DD] pt-6 text-xs text-[#747B8B]">
          <p>© {new Date().getFullYear()} LearnPath AI. Built for learners everywhere.</p>
          <p>Mastery indicators are study aids, not measures of intelligence.</p>
        </div>
      </div>
    </footer>
  );
}
