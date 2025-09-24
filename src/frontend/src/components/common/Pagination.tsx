'use client';

import {
  ChevronLeftIcon,
  ChevronRightIcon,
  ChevronDoubleLeftIcon,
  ChevronDoubleRightIcon
} from '@heroicons/react/24/outline';

interface PaginationProps {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  showFirstLast?: boolean;
  showPrevNext?: boolean;
  maxVisiblePages?: number;
}

export default function Pagination({
  currentPage,
  totalPages,
  onPageChange,
  showFirstLast = true,
  showPrevNext = true,
  maxVisiblePages = 5
}: PaginationProps) {
  if (totalPages <= 1) return null;

  const getVisiblePages = () => {
    const halfVisible = Math.floor(maxVisiblePages / 2);
    let startPage = Math.max(1, currentPage - halfVisible);
    let endPage = Math.min(totalPages, startPage + maxVisiblePages - 1);

    // Adjust startPage if we're near the end
    if (endPage - startPage + 1 < maxVisiblePages) {
      startPage = Math.max(1, endPage - maxVisiblePages + 1);
    }

    return Array.from(
      { length: endPage - startPage + 1 },
      (_, i) => startPage + i
    );
  };

  const visiblePages = getVisiblePages();

  const handlePageChange = (page: number) => {
    if (page >= 1 && page <= totalPages && page !== currentPage) {
      onPageChange(page);
    }
  };

  return (
    <nav className="flex items-center justify-center space-x-1" aria-label="ページネーション">
      {/* First Page */}
      {showFirstLast && currentPage > 1 && (
        <button
          onClick={() => handlePageChange(1)}
          className="relative inline-flex items-center px-2 py-2 text-sm font-medium text-gray-500 bg-white border border-gray-300 rounded-l-md hover:bg-gray-50 focus:z-10 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          aria-label="最初のページへ"
        >
          <ChevronDoubleLeftIcon className="h-4 w-4" />
        </button>
      )}

      {/* Previous Page */}
      {showPrevNext && (
        <button
          onClick={() => handlePageChange(currentPage - 1)}
          disabled={currentPage === 1}
          className={`relative inline-flex items-center px-2 py-2 text-sm font-medium border ${
            currentPage === 1
              ? 'text-gray-300 bg-gray-100 border-gray-300 cursor-not-allowed'
              : 'text-gray-500 bg-white border-gray-300 hover:bg-gray-50 focus:z-10 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500'
          } ${!showFirstLast ? 'rounded-l-md' : ''}`}
          aria-label="前のページへ"
        >
          <ChevronLeftIcon className="h-4 w-4" />
        </button>
      )}

      {/* Page Numbers */}
      {visiblePages.map((page) => (
        <button
          key={page}
          onClick={() => handlePageChange(page)}
          className={`relative inline-flex items-center px-3 py-2 text-sm font-medium border ${
            page === currentPage
              ? 'z-10 bg-primary-600 border-primary-600 text-white'
              : 'text-gray-500 bg-white border-gray-300 hover:bg-gray-50 focus:z-10 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500'
          }`}
          aria-label={`ページ ${page} へ`}
          aria-current={page === currentPage ? 'page' : undefined}
        >
          {page}
        </button>
      ))}

      {/* Show ellipsis if there are more pages */}
      {visiblePages[visiblePages.length - 1] < totalPages - 1 && (
        <span className="relative inline-flex items-center px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300">
          ...
        </span>
      )}

      {/* Last page number if not in visible range */}
      {visiblePages[visiblePages.length - 1] < totalPages && (
        <button
          onClick={() => handlePageChange(totalPages)}
          className="relative inline-flex items-center px-3 py-2 text-sm font-medium text-gray-500 bg-white border border-gray-300 hover:bg-gray-50 focus:z-10 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          aria-label={`最後のページ ${totalPages} へ`}
        >
          {totalPages}
        </button>
      )}

      {/* Next Page */}
      {showPrevNext && (
        <button
          onClick={() => handlePageChange(currentPage + 1)}
          disabled={currentPage === totalPages}
          className={`relative inline-flex items-center px-2 py-2 text-sm font-medium border ${
            currentPage === totalPages
              ? 'text-gray-300 bg-gray-100 border-gray-300 cursor-not-allowed'
              : 'text-gray-500 bg-white border-gray-300 hover:bg-gray-50 focus:z-10 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500'
          } ${!showFirstLast ? 'rounded-r-md' : ''}`}
          aria-label="次のページへ"
        >
          <ChevronRightIcon className="h-4 w-4" />
        </button>
      )}

      {/* Last Page */}
      {showFirstLast && currentPage < totalPages && (
        <button
          onClick={() => handlePageChange(totalPages)}
          className="relative inline-flex items-center px-2 py-2 text-sm font-medium text-gray-500 bg-white border border-gray-300 rounded-r-md hover:bg-gray-50 focus:z-10 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          aria-label="最後のページへ"
        >
          <ChevronDoubleRightIcon className="h-4 w-4" />
        </button>
      )}
    </nav>
  );
}