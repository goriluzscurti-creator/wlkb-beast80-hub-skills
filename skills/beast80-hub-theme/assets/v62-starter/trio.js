// Two sets of outlined numerals. Coordinates are aligned to the hand pivots.
const TrioFaces = (() => {
  const hands = '<div class="hand hour-arm"></div><div class="hand min-arm"></div><div class="hand sec-arm"></div><span class="axle"></span>';

  function round() {
    const custom = window.BEAST_SKIN?.clockRoundMarkup?.(hands);
    if (custom) return custom;
    const nine = 'M335 472 C377 472 410 501 410 542 Q410 568 383 602 L350 644 Q339 656 325 654 C301 653 291 626 306 607 L315 598 C282 594 260 575 260 541 C260 501 293 472 335 472Z M335 525 C309 525 309 563 335 563 C360 563 360 525 335 525Z';
    return `<svg class="face-svg" aria-hidden="true" viewBox="220 244 640 640" fill="currentColor" fill-rule="evenodd">
      <path d="M454 369 Q444 376 433 373 C415 368 411 344 427 331 L467 303 C489 287 514 299 514 326 V446 C514 487 454 487 454 446Z"/>
      <path d="M536 333 C547 309 566 293 602 293 C640 293 665 314 665 344 C665 369 650 385 634 400 L610 424 H632 C670 424 670 475 632 475 H562 C533 475 525 445 542 427 L588 381 C605 364 607 352 595 349 Q586 347 577 359 C560 378 524 361 536 333Z"/>
      <path d="${nine}"/><path transform="rotate(180 437.5 653.5)" d="${nine}"/>
      <path d="M746 471 C781 471 807 488 807 516 Q807 542 782 554 C804 559 815 577 815 598 C815 631 788 657 745 657 C719 657 699 650 687 639 C665 618 691 578 721 602 Q730 611 739 611 C759 611 760 583 740 583 H732 C705 583 705 545 732 545 H739 C756 545 756 520 739 520 Q731 520 724 527 C702 548 667 519 691 491 C703 477 722 471 746 471Z"/>
    </svg>${hands}`;
  }

  // Numerals flare out towards the rim. The stroke ends are trimmed by the lens.
  const glassType = `<svg class="face-svg" viewBox="94 228 892 892" aria-hidden="true" fill="currentColor">
    <path d="M338 248 Q393 327 415 541 Q416 559 436 556 Q453 556 451 543 Q440 344 399 216Z"/>
    <path d="M497 195 C554 284 466 308 476 386 C478 404 506 408 511 391 C531 307 642 290 641 374 C641 432 584 457 489 536 C477 546 482 557 499 557 L645 555 C676 555 678 533 655 533 L540 538 C602 483 652 459 676 408 C704 349 679 292 748 217Z"/>
    <path d="M79 482 C210 557 397 539 395 684 C393 825 193 819 114 911 L82 856 C209 802 334 807 342 684 C313 737 185 728 69 759 L66 701 C227 709 328 698 328 641 C329 583 215 571 68 536Z"/>
    <path d="M970 395 C914 493 710 511 685 585 C675 612 722 612 734 596 C789 522 885 541 1008 469Z"/>
    <path d="M1018 618 C936 646 846 642 801 646 C762 648 761 678 800 678 C859 678 941 674 1016 688Z"/>
    <path d="M1002 835 C890 808 758 798 727 746 C711 718 656 726 680 761 C729 832 870 818 971 908Z"/>
    <path d="M247 1044 C343 975 340 779 539 780 C622 780 677 815 700 850 C724 882 672 893 646 865 C616 833 583 816 541 816 C425 816 404 958 370 1048 C437 851 657 852 764 1119 L670 1155 C660 894 424 891 409 1140Z"/>
    <g opacity=".68">
      <path d="M190 388 L205 373 L340 503Z M830 342 L850 361 L725 483Z M857 999 L838 1018 L723 866Z M198 970 L181 953 L340 847Z"/>
    </g>
  </svg>`;
  function dome() {
    return `<div class="dome-bowl">${glassType}<div class="dome-fringe">${glassType}</div>
      <div class="dome-date"><span data-day></span><span data-date></span></div>
      ${hands}<div class="dome-rim"></div></div>`;
  }

  function dateText(art,now,locale) {
    const day=now.toLocaleDateString(locale,{weekday:'short'});
    const date=now.toLocaleDateString(locale,{month:'short',day:'numeric'});
    art.querySelector('[data-day]').textContent=day;
    art.querySelector('[data-date]').textContent=date;
  }
  // Prefer the reference's lower window. If the hands straddle 12 and 6,
  // use a compact two-line window closer to 3 or 9.
  function datePosition(art,angles) {
    const distance=(a,b)=>Math.abs((a-b+540)%360-180);
    const clear=a=>Math.min(distance(angles[0],a),distance(angles[1],a));
    const slot=clear(180)>65 ? 180 : clear(0)>65 ? 0 : clear(270)>clear(90) ? 270 : 90;
    const date=art.querySelector('.dome-date');
    if (+date.dataset.slot!==slot)date.dataset.slot=slot;
  }
  return { round, dome, dateText, datePosition };
})();
