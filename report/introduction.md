# Mathematical Equation Detection and LaTeX Conversion — Project Report

## 1. Introduction

Mathematical equations are a fundamental component of scientific and academic 
documents. However, extracting and processing these equations from digital 
documents such as PDFs remains a challenging problem. Equations are often 
embedded as images or rendered objects, making them inaccessible to standard 
text extraction tools.

This project addresses the problem of automated detection and extraction of 
mathematical equations from PDF documents, and their conversion into 
machine-readable LaTeX format. The ability to reliably extract equations has 
significant applications in [mention 2-3 areas — e.g. academic search engines, 
document digitization, accessibility tools for visually impaired students].

The core approach leverages Pix2Tex, a deep learning model based on the Vision 
Transformer (ViT) architecture, which takes an image of a mathematical equation 
as input and produces the corresponding LaTeX code as output. PDF parsing is 
handled using PyMuPDF, which enables automated extraction of embedded images 
from document pages.

Initial experiments on [X] equations extracted from ArXiv mathematics papers 
demonstrate that image quality significantly impacts conversion accuracy. Clean, 
isolated equation images yield accurate LaTeX output, while images containing 
surrounding text or artifacts result in degraded performance.

The remainder of this report is organized as follows: Section 2 reviews related 
work, Section 3 describes the methodology, Section 4 presents experimental 
results, and Section 5 concludes with observations and future directions.
